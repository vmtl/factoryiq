"""Management cost accounting derived from a validated synthetic baseline."""
import argparse
import hashlib
import json
import shutil
from collections import Counter, defaultdict
from pathlib import Path
import duckdb

ROOT=Path(__file__).resolve().parents[1]

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def rounded(n,d):
    """Nonnegative rational rounded half up; used for new overhead allocations."""
    return (2*n+d)//(2*d)

def build(source, source_report, out, config_dir=None, bulk=False):
    source=source.resolve()
    report=json.loads(source_report.read_text())
    if not report["passed"]: raise ValueError("Analytics source did not pass")
    out.mkdir(parents=True,exist_ok=True)
    dest=(out/"factoryiq_finance.duckdb").resolve()
    if source==dest: raise ValueError("Source and destination must differ")
    source_hash=sha(source)
    shutil.copyfile(source,dest)
    con=duckdb.connect(str(dest))
    con.execute("SET TimeZone='UTC'")
    con.execute("CREATE SCHEMA IF NOT EXISTS finance")
    config_files=("factory_design.json","master_data.json","pilot_policy.json")
    config_dir=Path(config_dir) if config_dir is not None else ROOT/"config"
    raw=[(config_dir/f).read_bytes() for f in config_files]
    config_hash=hashlib.sha256(b"\0".join(raw)).hexdigest()
    d,m,p=map(json.loads,raw)
    policy=m["cost_model"]
    def rows(sql): return con.execute(sql).fetchall()
    def scalar(sql): return rows(sql)[0][0]
    checks={}
    def eq(name,actual,expected):
        checks[name]={"passed":actual==expected,"actual":actual,"expected":expected}
    manifest=rows("SELECT run_id,scenario_id,source_type,config_hash FROM run_manifest")
    if len(manifest)!=1: raise ValueError("Finance pilot requires exactly one run/scenario")
    run,scenario,source_type,original_hash=manifest[0]
    if source_type!="synthetic" or config_hash!=original_hash:
        raise ValueError("Source manifest does not match local synthetic policy")
    eq("policy_hash",config_hash,original_hash)
    eq("source_report_manifest",report["source_manifest"][0]["config_hash"],original_hash)
    eq("source_report_run",report["source_manifest"][0]["run_id"],run)
    eq("source_report_scenario",report["source_manifest"][0]["scenario_id"],scenario)
    prefix=(run,scenario,"synthetic")
    workers={e["id"]:e for e in m["employees"]}
    scheduled=rows("SELECT local_date,shift_id,planned_minutes FROM shift_calendar ORDER BY local_date,shift_id")
    days=sorted({r[0] for r in scheduled})
    plan_by_day=Counter()
    shift_keys=set()
    for day,shift,minutes in scheduled:
        shift_keys.add((day,shift))
        plan_by_day[day]+=minutes*len(m["resources"])
    wage={}; direct=Counter(); used=Counter(); allocated=Counter(); cumulative=Counter()
    for day in days:
        for eid,e in workers.items():
            if e["shift"]!="D" and (day,e["shift"]) not in shift_keys: continue
            minutes=policy["day_support_paid_minutes"] if e["shift"]=="D" else policy["paid_minutes_per_shift"]
            cents=rounded(minutes*e["hourly_rate_cents"]*(100+policy["labor_burden_pct"]),6000)
            wage[(day,eid)]=(minutes,cents)
    per_serial=defaultdict(Counter)
    reconstructed=Counter()
    alloc_rows=[]
    events=rows("""SELECT event_id,serial_id,employee_id,
      CAST(timezone('America/Chicago',start_utc) AS DATE) d,
      date_diff('minute',start_utc,end_utc) AS operation_minutes
      FROM production_event ORDER BY d,end_utc,event_id""")
    for event,serial,eid,day,minutes in events:
        # Original pilot uses Python round per operation, including banker's rounding.
        labor=round(minutes*workers[eid]["hourly_rate_cents"]*(100+policy["labor_burden_pct"])/6000)
        variable=round(minutes*policy["variable_overhead_cents_per_resource_run_hour"]/60)
        reconstructed[(serial,"direct_labor")]+=labor
        reconstructed[(serial,"variable_overhead")]+=variable
        direct[(day,eid)]+=labor; used[(day,eid)]+=minutes
        # Normal capacity allocation: cumulative rounding ensures exact daily cents.
        fixed=policy["fixed_overhead_cents_per_workday"]
        before=rounded(cumulative[day]*fixed,plan_by_day[day])
        cumulative[day]+=minutes
        charge=rounded(cumulative[day]*fixed,plan_by_day[day])-before
        allocated[day]+=charge
        per_serial[serial]["allocated_fixed_overhead"]+=charge
        alloc_rows.append(prefix+(event,serial,day,minutes,charge))
    for serial,amount in rows("""SELECT x.serial_id,sum(x.quantity*l.unit_cost_cents)
        FROM material_movement x JOIN material_lot l USING(run_id,scenario_id,lot_id)
        WHERE x.from_state='RAW' AND x.to_state='WIP' GROUP BY x.serial_id"""):
        if amount!=int(amount): raise ValueError("Fractional cents outside pilot scope")
        reconstructed[(serial,"material_issue")]+=int(amount)
    original={(serial,kind):int(amount) for serial,kind,amount in rows("SELECT serial_id,cost_type,sum(amount_cents) FROM cost_event GROUP BY ALL")}
    eq("source_cost_events_reconstructed",sum(1 for k in original.keys()|reconstructed.keys() if original.get(k,0)!=reconstructed.get(k,0)),0)
    for (serial,kind),amount in original.items():
        per_serial[serial][kind]+=amount
    eq("operator_payroll_coverage",sum(k not in wage or v>wage[k][1] or used[k]>wage[k][0] for k,v in direct.items()),0)
    payroll=[]
    for (day,eid),(minutes,cents) in sorted(wage.items()):
        payroll.append(prefix+(day,eid,workers[eid]["role"],minutes,used[(day,eid)],cents,direct[(day,eid)],cents-direct[(day,eid)]))
    overhead=[]
    for day in days:
        fixed=policy["fixed_overhead_cents_per_workday"]
        overhead.append(prefix+(day,plan_by_day[day],cumulative[day],fixed,allocated[day],fixed-allocated[day]))
    eq("fixed_capacity_not_exceeded",sum(cumulative[day]>plan_by_day[day] for day in days),0)
    eq("fixed_overhead_not_overallocated",sum(allocated[day]>policy["fixed_overhead_cents_per_workday"] for day in days),0)
    eq("payroll_cents_reconcile",sum(x[-3] for x in payroll),sum(x[-2]+x[-1] for x in payroll))
    eq("fixed_cents_reconcile",sum(x[-3] for x in overhead),sum(x[-2]+x[-1] for x in overhead))
    units=rows("SELECT serial_id,sku,disposition FROM unit ORDER BY serial_id")
    serial_revenue={serial:int(price) for serial,price in rows("""SELECT ss.serial_id,o.unit_price_cents
      FROM shipment_serial ss JOIN shipment_line s USING(run_id,scenario_id,shipment_id,line_id)
      JOIN customer_order_line o ON o.run_id=s.run_id AND o.scenario_id=s.scenario_id AND o.order_id=s.order_id AND o.line_id=s.order_line_id""")}
    eq("shipped_serial_revenue_coverage",set(serial_revenue)=={s for s,k,state in units if state=="SHIPPED"},True)
    unit_data=[]
    for serial,sku,state in units:
        c=per_serial[serial]
        material,labor,variable,fixed=(c[k] for k in ("material_issue","direct_labor","variable_overhead","allocated_fixed_overhead"))
        unit_data.append(prefix+(serial,sku,state,material,labor,variable,fixed,material+labor+variable+fixed,serial_revenue.get(serial,0)))
    eq("unit_cost_coverage",set(per_serial)=={s for s,k,state in units},True)
    eq("known_dispositions",sum(state not in ("WIP","PACKED","SHIPPED","SCRAP") for s,k,state in units),0)
    def table(name,columns,data):
        con.execute(f"CREATE OR REPLACE TABLE finance.{name} ({columns})")
        if data:
            if bulk:
                import sys
                sys.path.insert(0,str(ROOT/"scripts"))
                from bulk_load import copy_rows
                copy_rows(con,f"finance.{name}",data)
            else:
                con.executemany(f"INSERT INTO finance.{name} VALUES ("+",".join("?" for _ in data[0])+")",data)
    provenance="run_id VARCHAR,scenario_id VARCHAR,source_type VARCHAR,"
    table("unit_cost",provenance+"serial_id VARCHAR,sku VARCHAR,disposition VARCHAR,material_cents BIGINT,direct_labor_cents BIGINT,variable_overhead_cents BIGINT,allocated_fixed_cents BIGINT,total_cost_cents BIGINT,revenue_cents BIGINT",unit_data)
    table("payroll_day",provenance+"local_date DATE,employee_id VARCHAR,role VARCHAR,paid_minutes BIGINT,production_minutes BIGINT,loaded_payroll_cents BIGINT,assigned_direct_cents BIGINT,period_payroll_cents BIGINT",payroll)
    table("fixed_overhead_day",provenance+"local_date DATE,normal_capacity_minutes BIGINT,run_minutes BIGINT,fixed_overhead_cents BIGINT,allocated_cents BIGINT,unallocated_cents BIGINT",overhead)
    table("fixed_allocation_event",provenance+"event_id VARCHAR,serial_id VARCHAR,local_date DATE,run_minutes BIGINT,allocated_cents BIGINT",alloc_rows)
    con.execute("""CREATE OR REPLACE VIEW finance.raw_inventory AS
      WITH a AS (SELECT x.run_id,x.scenario_id,l.material_id,
       sum(CASE WHEN x.from_state='OPENING' THEN x.quantity*l.unit_cost_cents ELSE 0 END)::BIGINT opening_cents,
       sum(CASE WHEN x.from_state='SUPPLIER' THEN x.quantity*l.unit_cost_cents ELSE 0 END)::BIGINT purchases_received_cents,
       sum(CASE WHEN x.from_state='RAW' AND x.to_state='WIP' THEN x.quantity*l.unit_cost_cents ELSE 0 END)::BIGINT issued_cents,
       sum(CASE WHEN x.to_state='RAW' THEN x.quantity*l.unit_cost_cents WHEN x.from_state='RAW' THEN -x.quantity*l.unit_cost_cents ELSE 0 END)::BIGINT closing_raw_cents
       FROM material_movement x JOIN material_lot l USING(run_id,scenario_id,lot_id) GROUP BY ALL)
      SELECT * FROM a""")
    con.execute("""CREATE OR REPLACE VIEW finance.sku_margin AS
      SELECT run_id,scenario_id,sku,count(*) FILTER(WHERE disposition='SHIPPED') shipped_units,
       sum(revenue_cents) revenue_cents,
       sum(CASE WHEN disposition='SHIPPED' THEN total_cost_cents ELSE 0 END) cogs_cents,
       sum(revenue_cents)-sum(CASE WHEN disposition='SHIPPED' THEN total_cost_cents ELSE 0 END) gross_margin_cents,
       sum(CASE WHEN disposition='SCRAP' THEN total_cost_cents ELSE 0 END) scrap_loss_cents,
       sum(CASE WHEN disposition='WIP' THEN total_cost_cents ELSE 0 END) ending_wip_cents,
       sum(CASE WHEN disposition='PACKED' THEN total_cost_cents ELSE 0 END) ending_fg_cents
       FROM finance.unit_cost GROUP BY ALL""")
    def total(table,col):
        return int(scalar(f"SELECT coalesce(sum({col}),0) FROM finance.{table}"))
    ledger={
       "revenue_cents":total("unit_cost","revenue_cents"),
       "cogs_cents":total("sku_margin","cogs_cents"),
       "scrap_loss_cents":total("sku_margin","scrap_loss_cents"),
       "ending_wip_cents":total("sku_margin","ending_wip_cents"),
       "ending_fg_cents":total("sku_margin","ending_fg_cents"),
       "opening_raw_cents":total("raw_inventory","opening_cents"),
       "purchases_received_cents":total("raw_inventory","purchases_received_cents"),
       "closing_raw_cents":total("raw_inventory","closing_raw_cents"),
       "material_issued_cents":total("unit_cost","material_cents"),
       "loaded_payroll_cents":total("payroll_day","loaded_payroll_cents"),
       "assigned_direct_labor_cents":total("unit_cost","direct_labor_cents"),
       "period_payroll_cents":total("payroll_day","period_payroll_cents"),
       "variable_overhead_cents":total("unit_cost","variable_overhead_cents"),
       "fixed_overhead_cents":total("fixed_overhead_day","fixed_overhead_cents"),
       "allocated_fixed_cents":total("unit_cost","allocated_fixed_cents"),
       "unallocated_fixed_cents":total("fixed_overhead_day","unallocated_cents"),
    }
    l=ledger
    l["gross_margin_cents"]=l["revenue_cents"]-l["cogs_cents"]
    l["modeled_plant_operating_surplus_cents"]=l["gross_margin_cents"]-l["scrap_loss_cents"]-l["period_payroll_cents"]-l["unallocated_fixed_cents"]
    l["gross_margin_pct"]=round(100*l["gross_margin_cents"]/l["revenue_cents"],4) if l["revenue_cents"] else None
    l["modeled_plant_operating_margin_pct"]=round(100*l["modeled_plant_operating_surplus_cents"]/l["revenue_cents"],4) if l["revenue_cents"] else None
    eq("raw_material_dollars",l["opening_raw_cents"]+l["purchases_received_cents"],l["closing_raw_cents"]+l["material_issued_cents"])
    eq("material_issue_cost",total("raw_inventory","issued_cents"),l["material_issued_cents"])
    eq("raw_material_by_id",scalar("SELECT count(*) FROM finance.raw_inventory WHERE opening_cents+purchases_received_cents<>issued_cents+closing_raw_cents OR closing_raw_cents<0"),0)
    eq("labor_dollars",l["loaded_payroll_cents"],l["assigned_direct_labor_cents"]+l["period_payroll_cents"])
    eq("fixed_overhead_dollars",l["fixed_overhead_cents"],l["allocated_fixed_cents"]+l["unallocated_fixed_cents"])
    eq("fixed_event_allocation",total("fixed_allocation_event","allocated_cents"),l["allocated_fixed_cents"])
    eq("unit_cost_dollars",total("unit_cost","total_cost_cents"),l["cogs_cents"]+l["scrap_loss_cents"]+l["ending_wip_cents"]+l["ending_fg_cents"])
    eq("input_cost_dollars",total("unit_cost","total_cost_cents"),l["material_issued_cents"]+l["assigned_direct_labor_cents"]+l["variable_overhead_cents"]+l["allocated_fixed_cents"])
    eq("all_plant_cost_dollars",l["material_issued_cents"]+l["loaded_payroll_cents"]+l["variable_overhead_cents"]+l["fixed_overhead_cents"],l["cogs_cents"]+l["scrap_loss_cents"]+l["ending_wip_cents"]+l["ending_fg_cents"]+l["period_payroll_cents"]+l["unallocated_fixed_cents"])
    eq("dispatch_revenue",l["revenue_cents"],report["plant_service"][0]["revenue_cents"])
    expected={x["cost_type"]:x["cost_cents"] for x in report["tracked_cost"]}
    for kind,key in (("material_issue","material_issued_cents"),("direct_labor","assigned_direct_labor_cents"),("variable_overhead","variable_overhead_cents")):
        eq("analytics_"+kind,l[key],expected[kind])
    eq("shipped_unit_count",total("sku_margin","shipped_units"),report["plant_service"][0]["shipped_units"])
    eq("source_database_unchanged",sha(source),source_hash)
    def json_rows(sql):
        return json.loads(scalar("SELECT coalesce(to_json(list(t)),'[]') FROM ("+sql+") t"))
    result={"passed":all(x["passed"] for x in checks.values()),"source_type":"synthetic","source_sha256":source_hash,
      "run_id":run,"scenario_id":scenario,"checks":checks,"ledger":ledger,"sku_margin":json_rows("SELECT * FROM finance.sku_margin ORDER BY sku")}
    table("plant_statement",provenance+"metric VARCHAR,amount_cents BIGINT",[prefix+(k,v) for k,v in ledger.items() if k.endswith("_cents")])
    for name in ("unit_cost","payroll_day","fixed_overhead_day","fixed_allocation_event","raw_inventory","sku_margin","plant_statement"):
        path=str((out/f"{name}.csv").resolve()).replace("'","''")
        con.execute(f"COPY (SELECT * FROM finance.{name} ORDER BY ALL) TO '{path}' (FORMAT CSV,HEADER TRUE)")
    con.close()
    (out/"finance_validation.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(json.dumps(result,indent=2,sort_keys=True))
    if not result["passed"]: raise SystemExit(1)

if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("--source",required=True,type=Path)
    a.add_argument("--source-report",required=True,type=Path)
    a.add_argument("--out",type=Path,default=ROOT/"build"/"finance")
    args=a.parse_args()
    build(args.source,args.source_report,args.out)
