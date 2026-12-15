"""Fixed-order counterfactual: vary production/replenishment plan, not customer demand."""
import argparse
import gc
import hashlib
import importlib.util
import json
import shutil
import sys
from pathlib import Path
import duckdb

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"scripts"))
from pilot import simulate, write_database, CONFIG
from validate_pilot import validate

def load_module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def dump(path,obj): path.write_text(json.dumps(obj,indent=2,sort_keys=True)+"\n")
ORDER_SQL="""SELECT order_id,line_id,customer_id,sku,ordered_qty,CAST(order_utc AS VARCHAR),CAST(due_utc AS VARCHAR),unit_price_cents
FROM customer_order_line ORDER BY order_id,line_id"""
def summary(path):
    con=duckdb.connect(str(path),read_only=True)
    con.execute("SET TimeZone='UTC'")
    def q(sql): return con.execute(sql).fetchall()
    def js(sql): return json.loads(q("SELECT to_json(list(t)) FROM ("+sql+") t")[0][0])
    result={"orders_by_due_month":js("""SELECT date_trunc('month',timezone('America/Chicago',due_utc))::DATE due_month,
        count(*) FILTER(WHERE matured) matured_lines,count(*) FILTER(WHERE delivered_otif) otif_lines,
        count(*) FILTER(WHERE delivered_otif)::DOUBLE/nullif(count(*) FILTER(WHERE matured),0) delivery_otif,
        sum(ordered_qty) ordered_qty,sum(open_qty) open_qty FROM analytics.order_service
        GROUP BY ALL ORDER BY due_month"""),
       "service_by_sku":js("""SELECT sku,count(*) FILTER(WHERE matured) matured_lines,count(*) FILTER(WHERE delivered_otif) otif_lines,
         count(*) FILTER(WHERE delivered_otif)::DOUBLE/nullif(count(*) FILTER(WHERE matured),0) delivery_otif,
         sum(ordered_qty) ordered_qty,sum(shipped_qty) shipped_qty,sum(open_qty) open_qty
         FROM analytics.order_service GROUP BY ALL ORDER BY sku"""),
       "wip_peak":int(q("SELECT max(ending_wip_units) FROM analytics.daily_production")[0][0]),
       "fg_peak":int(q("SELECT max(ending_fg_units) FROM analytics.daily_production")[0][0])}
    con.close();return result

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--source",type=Path,required=True)
    ap.add_argument("--scenario",required=True)
    ap.add_argument("--out",type=Path,required=True)
    args=ap.parse_args()
    src=args.source.resolve(); out=args.out.resolve()
    config=json.loads((ROOT/"config/service_experiment.json").read_text())
    plan=dict(zip(config["sku_order"],config["plans"][args.scenario]))
    reports=[json.loads((src/p).read_text()) for p in ("production/validation.json","analytics/analytics_validation.json","finance/finance_validation.json","monthly_validation.json")]
    if not all(r["passed"] for r in reports): raise ValueError("Annual source validation failed")
    source_db=src/"finance/factoryiq_finance.duckdb"
    source_hash=sha(source_db)
    source=duckdb.connect(str(source_db),read_only=True)
    source.execute("SET TimeZone='UTC'")
    demand=source.execute(ORDER_SQL).fetchall()
    manifest=source.execute("SELECT seed,scenario_id,config_hash FROM run_manifest").fetchone()
    source.close()
    raw=[(src/"config"/f).read_bytes() for f in CONFIG]
    if manifest!=(config["seed"],"annual_baseline",hashlib.sha256(b"\0".join(raw)).hexdigest()):
        raise ValueError("Unexpected annual source")
    if len({x[0] for x in demand})!=len(demand): raise ValueError("Expected single-line orders")
    cfg=out/"config"; cfg.mkdir(parents=True)
    for name in CONFIG: shutil.copyfile(src/"config"/name,cfg/name)
    p=json.loads((cfg/"pilot_policy.json").read_text())
    p.update(scenario_id=args.scenario,daily_plan_by_sku=plan,fixed_demand_by_order={x[0]:{"sku":x[3],"quantity":x[4]} for x in demand})
    dump(cfg/"pilot_policy.json",p)
    # json sorting would change SKU iteration and RNG sequence, so restore plan order.
    (cfg/"pilot_policy.json").write_text(json.dumps(p,indent=2)+"\n")
    rows=simulate(config_dir=cfg)
    prod=out/"production"
    con=write_database(rows,prod,bulk=True)
    result=validate(con)
    actual=con.execute(ORDER_SQL).fetchall()
    # The source and generated rows include exact quantities, dates, customers and prices.
    checks={"identical_order_lines":actual==demand,
       "identical_demand_total":result["metrics"]["demand_units"]==reports[0]["metrics"]["demand_units"],
       "planned_units":result["metrics"]["planned_units"]==261*sum(plan.values()),
       "same_headcount":con.execute("SELECT count(*) FROM employee").fetchone()[0]==27,
       "same_resources":con.execute("SELECT count(*) FROM resource").fetchone()[0]==10}
    con.close();del rows;gc.collect()
    if args.scenario=="control_80":
        checks["control_production_replay"]=result["metrics"]==reports[0]["metrics"]
    result["experiment_checks"]=checks
    result["passed"]=result["passed"] and all(checks.values())
    dump(prod/"validation.json",result)
    print(json.dumps(result,sort_keys=True),flush=True)
    if not result["passed"]: raise SystemExit(1)
    analytics=load_module("service_analytics",ROOT/"analytics/build.py")
    analytics.build(prod/"factoryiq.duckdb",prod/"validation.json",out/"analytics")
    finance=load_module("service_finance",ROOT/"finance/build.py")
    finance.build(out/"analytics/factoryiq_analytics.duckdb",out/"analytics/analytics_validation.json",out/"finance",config_dir=cfg,bulk=True)
    a=json.loads((out/"analytics/analytics_validation.json").read_text())
    f=json.loads((out/"finance/finance_validation.json").read_text())
    checks["source_unchanged"]=sha(source_db)==source_hash
    if args.scenario=="control_80":
        checks["control_finance_replay"]=f["ledger"]==reports[2]["ledger"]
        checks["control_service_replay"]=a["plant_service"]==reports[1]["plant_service"]
    result={"passed":all(checks.values()) and a["passed"] and f["passed"],"checks":checks,
        "source_type":"synthetic","scenario":args.scenario,"plan":plan,"daily_plan":sum(plan.values()),"source_sha256":source_hash,
        "production":json.loads((prod/"validation.json").read_text())["metrics"],
        "service":a["plant_service"][0],"ledger":f["ledger"],
        "diagnostics":summary(out/"finance/factoryiq_finance.duckdb"),
        "source_diagnostics":summary(source_db),
        "validation_counts":{"production":len(json.loads((prod/"validation.json").read_text())["checks"]),"analytics":len(a["checks"]),"finance":len(f["checks"])}}
    evidence=out/"evidence";evidence.mkdir()
    for name in CONFIG: shutil.copyfile(cfg/name,evidence/name)
    for path in (prod/"validation.json",out/"analytics/analytics_validation.json",out/"finance/finance_validation.json"):
        shutil.copyfile(path,evidence/path.name)
    dump(evidence/"scenario_summary.json",result)
    print(json.dumps(result,sort_keys=True),flush=True)
    if not result["passed"]: raise SystemExit(1)
if __name__=="__main__": main()
