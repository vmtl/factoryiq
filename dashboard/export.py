"""Build a read-only, self-contained dashboard from validated workflow artifacts."""
import argparse,csv,hashlib,json
from pathlib import Path
import duckdb

ROOT=Path(__file__).resolve().parent
SOURCES={
 "warehouse":{"run":49632249877,"artifact":16924615592,"name":"Annual dbt warehouse"},
 "service":{"run":49609608236,"artifact":16914435323,"name":"Fixed-order service experiment"},
 "forecast":{"run":49634163554,"artifact":16924531593,"name":"Demand forecast study"},
 "inventory":{"run":49636008680,"artifact":16925345693,"name":"Constrained inventory replay"},
 "reliability":{"run":49601609161,"artifact":16908149335,"name":"Predictive maintenance experiment"},
}

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def load(path): return json.loads(path.read_text())
def validated(path):
    x=load(path)
    if not x["passed"]: raise ValueError(f"Validation failed: {path}")
    return x
def read_csv(path,strings):
    with path.open(newline="") as f:
        return [{k:(v if k in strings else None if v=="" else float(v) if "." in v or "e" in v.lower() else int(v)) for k,v in r.items()} for r in csv.DictReader(f)]
def main():
    ap=argparse.ArgumentParser()
    for key in SOURCES: ap.add_argument("--"+key,type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    a=ap.parse_args()
    w=validated(a.warehouse/"warehouse_validation.json")
    wmanifest=load(a.warehouse/"ingestion_manifest.json")
    service=validated(a.service/"comparison.json")
    forecast=validated(a.forecast/"forecast_report.json")
    inventory=validated(a.inventory/"inventory_report.json")
    ml=validated(a.reliability/"model_evaluation.json")
    mldata=validated(a.reliability/"data_validation.json")
    db=a.warehouse/"factoryiq.duckdb"
    digest=sha(db)
    checks={}
    def check(name,value):
        checks[name]=bool(value)
        if not value: raise ValueError(f"Dashboard gate failed: {name}")
    check("source_scope",w["source_scope"]=="annual_2025" and wmanifest["pilot_workflow_run"]==49606411563)
    check("study_source_match",forecast["source_db_sha256"]==inventory["warehouse_db_sha256"]==digest and forecast["source_workflow_run"]==SOURCES["warehouse"]["run"] and inventory["forecast_report_sha256"]==sha(a.forecast/"forecast_report.json"))
    check("reliability_config_match",ml["config_hash"]==mldata["config_hash"] and len(ml["results"])==12)
    con=duckdb.connect(str(db),read_only=True);con.execute("SET TimeZone='UTC'")
    def query(q):
        return json.loads(con.execute("SELECT coalesce(to_json(list(t)),'[]') FROM ("+q+") t").fetchone()[0])
    manifest=query("SELECT run_id,scenario_id,source_type,start_date,end_date FROM silver.stg_run_manifest")
    check("baseline_manifest",len(manifest)==1 and manifest[0]["scenario_id"]=="annual_baseline" and manifest[0]["source_type"]=="synthetic" and manifest[0]["start_date"]=="2025-01-01" and manifest[0]["end_date"]=="2025-12-31")
    tables={
      "monthly":query("SELECT * EXCLUDE(run_id,scenario_id) FROM gold.mart_monthly_plant ORDER BY report_month"),
      "daily":query("SELECT * EXCLUDE(run_id,scenario_id) FROM gold.mart_daily_production ORDER BY local_date"),
      "station_month":query("SELECT * EXCLUDE(run_id,scenario_id) FROM gold.mart_monthly_station ORDER BY report_month,station_id"),
      "station_year":query("SELECT * EXCLUDE(run_id,scenario_id) FROM gold.mart_station_month ORDER BY station_id"),
      "quality":query("SELECT * EXCLUDE(run_id,scenario_id) FROM gold.mart_quality_by_sku ORDER BY sku"),
      "sku_margin":query("SELECT * EXCLUDE(run_id,scenario_id) FROM gold.mart_fin_sku_margin ORDER BY sku"),
      "statement":query("SELECT metric,amount_cents FROM gold.mart_fin_plant_statement ORDER BY metric"),
      "due_month":query("SELECT * EXCLUDE(run_id,scenario_id) FROM gold.mart_due_month_service ORDER BY due_month"),
      "service_cohort":query("""SELECT date_trunc('month',timezone('America/Chicago',due_utc))::DATE due_month,sku,customer_id,
      count(*) order_lines,count(*) FILTER(WHERE matured) matured_lines,count(*) FILTER(WHERE delivered_otif) otif_lines,
      sum(ordered_qty) ordered_units,sum(shipped_qty) shipped_units,sum(open_qty) open_units,sum(in_transit_qty) in_transit_units
      FROM gold.mart_order_service GROUP BY ALL ORDER BY due_month,sku,customer_id"""),
      "maintenance":query("SELECT * EXCLUDE(run_id,scenario_id) FROM gold.mart_maintenance_summary ORDER BY resource_id,kind")
    }
    con.close()
    check("warehouse_grains",len(tables["monthly"])==12 and len(tables["daily"])==365 and len(tables["station_month"])==84 and len(tables["quality"])==6 and len(tables["sku_margin"])==6 and len(tables["statement"])==18 and len(tables["due_month"])==13)
    totals={k:sum(r[k] for r in tables["monthly"]) for k in ["planned_units","started_units","released_units","scrapped_units","shipped_units","revenue_cents","cogs_cents","modeled_plant_operating_surplus_cents"]}
    ledger={r["metric"]:r["amount_cents"] for r in tables["statement"]}
    check("baseline_production_finance",totals["started_units"]==20880 and totals["released_units"]==totals["shipped_units"]==20577 and totals["scrapped_units"]==303 and all(totals[x]==ledger[x] for x in ("revenue_cents","cogs_cents","modeled_plant_operating_surplus_cents")))
    cohort_keys=["order_lines","matured_lines","otif_lines","ordered_units","shipped_units","open_units","in_transit_units"]
    due={k:sum(r[k] for r in tables["due_month"]) for k in cohort_keys}
    check("service_cohort_parity",all(due[k]==sum(r[k] for r in tables["service_cohort"]) for k in cohort_keys) and due["ordered_units"]==20995 and due["matured_lines"]==1548 and due["otif_lines"]==412)
    controls=[r for r in service["rows"] if r["scenario"]=="control_80"]
    check("service_control_parity",len(service["rows"])==3 and len(controls)==1 and controls[0]["demand_units"]==due["ordered_units"] and controls[0]["shipped_units"]==totals["shipped_units"] and controls[0]["revenue_cents"]==ledger["revenue_cents"] and controls[0]["otif_order_lines"]==due["otif_lines"] and controls[0]["matured_order_lines"]==due["matured_lines"])
    # Only selected-model weekly aggregates are needed in the dashboard; output source CSV remains in forecast artifact.
    backtest=[]
    with (a.forecast/"backtest.csv").open(newline="") as f:
        for r in csv.DictReader(f):
            if r["split"]=="test" and r["method"]==forecast["selected_method"]:
                backtest.append({"week_start":r["week_start"],"sku":r["sku"],"actual_units":int(r["actual_units"]),"forecast_units":float(r["forecast_units"])})
    check("forecast_holdout",len(backtest)==78 and len({(r["week_start"],r["sku"]) for r in backtest})==78 and sum(r["actual_units"] for r in backtest)==inventory["demand_units"]==5214)
    invweekly=read_csv(a.inventory/"policy_week.csv",{"policy","week_start"})
    check("inventory_weekly_parity",len(invweekly)==65 and all(sum(x["allocated_starts"] for x in invweekly if x["policy"]==r["policy"])==r["allocated_starts"] and max((x for x in invweekly if x["policy"]==r["policy"]),key=lambda x:x["week_start"])["ending_backlog"]==r["ending_backlog"] for r in inventory["summary"]))
    reliability=[{k:r[k] for k in ("scenario_id","model","test_rows","test_prevalence","test_average_precision","test_roc_auc","test_brier")} | {k:r["test_policy"][k] for k in ("false_alerts","detected_episodes","eligible_failure_episodes","episode_recall","median_lead_operating_hours","policy_loss_units")} for r in ml["results"]]
    check("database_unchanged",sha(db)==digest)
    template=(ROOT/"index.html").read_text()
    check("template_slots",all(template.count(s)==1 for s in ("/*__STYLE__*/","/*__APP__*/","__FACTORY_DATA__")))
    result={"source_type":"synthetic","baseline":manifest[0],"sources":SOURCES,
      "validation":{"passed":all(checks.values()),"checks":checks,
          "warehouse_rows":w["bronze_rows"],"warehouse_tables":w["bronze_tables"],"warehouse_models":48,"warehouse_dbt_tests":154,
          "warehouse_reconciliation_checks":len(w["checks"]),"warehouse_sha256":digest},
      "tables":tables,"totals":totals,"due":due,"service":service["rows"],
      "forecast":{"selected_method":forecast["selected_method"],"metrics":forecast["aggregate_metrics"],"weekly":backtest,"availability":forecast["availability_summary"],"limitations":forecast["limitations"]},
      "inventory":{"summary":inventory["summary"],"weekly":invweekly,"cost_sensitivity":inventory["cost_sensitivity"],"limitations":inventory["limitations"]},
      "reliability":{"results":reliability,"warning":ml["warning"]}}
    a.out.mkdir(parents=True,exist_ok=False)
    payload=json.dumps(result,separators=(",",":"),allow_nan=False)
    (a.out/"dashboard_data.json").write_text(payload+"\n")
    html=template.replace("/*__STYLE__*/",(ROOT/"style.css").read_text()).replace("/*__APP__*/",(ROOT/"app.js").read_text()).replace("__FACTORY_DATA__",payload.replace("<","\\u003c"))
    (a.out/"index.html").write_text(html)
    print(json.dumps({"passed":True,"checks":checks,"data_bytes":len(payload),"html_bytes":len(html)},indent=2))

if __name__=="__main__": main()
