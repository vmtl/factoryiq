"""Create a derived analytics database and auditable CSV/JSON exports from a validated pilot."""
import argparse
import hashlib
import json
import math
import shutil
from pathlib import Path
import duckdb

ROOT=Path(__file__).resolve().parents[1]
VIEWS=("resource_shift","station_month","quality_by_sku","daily_production","order_service","customer_service","material_balance","maintenance_summary","tracked_cost")

def build(source, baseline_report, out):
    source=source.resolve()
    report=json.loads(baseline_report.read_text())
    if not report["passed"]: raise ValueError("Source pilot did not pass validation")
    out.mkdir(parents=True,exist_ok=True)
    dest=(out/"factoryiq_analytics.duckdb").resolve()
    if source==dest: raise ValueError("Source and output database must differ")
    digest=hashlib.sha256(source.read_bytes()).hexdigest()
    shutil.copyfile(source,dest)
    con=duckdb.connect(str(dest))
    con.execute("SET TimeZone='UTC'")
    con.execute((ROOT/"analytics/kpis.sql").read_text())
    def scalar(q): return con.execute(q).fetchone()[0]
    def total(view,col): return int(scalar(f"SELECT coalesce(sum({col}),0) FROM analytics.{view}"))
    checks={}
    def expect(name,actual,expected):
        checks[name]={"passed":actual==expected,"actual":actual,"expected":expected}
    expect("single_baseline",scalar("SELECT count(*) FROM run_manifest"),1)
    expect("source_synthetic",scalar("SELECT count(*) FROM run_manifest WHERE source_type<>'synthetic'"),0)
    expect("resource_shift_grain",scalar("SELECT count(*) FROM analytics.resource_shift"),scalar("SELECT count(*) FROM shift_calendar CROSS JOIN resource"))
    expect("calendar_reconciles",scalar("""SELECT count(*) FROM analytics.resource_shift WHERE calendar_minutes<>planned_minutes+break_minutes OR planned_minutes<>run_minutes+idle_minutes+down_minutes+maintenance_minutes OR run_minutes<>event_run_minutes"""),0)
    expect("operation_coverage",total("resource_shift","operation_attempts"),report["metrics"]["production_events"])
    expect("performance_exceptions",scalar("SELECT count(*) FROM analytics.resource_shift WHERE performance_exception"),0)
    expect("ratio_bounds",scalar("""SELECT count(*) FROM analytics.resource_shift WHERE availability NOT BETWEEN 0 AND 1 OR weighted_quality NOT BETWEEN 0 AND 1 OR oee NOT BETWEEN 0 AND 1 OR first_pass_yield NOT BETWEEN 0 AND 1"""),0)
    expect("oee_identity",scalar("""SELECT count(*) FROM analytics.resource_shift WHERE performance IS NOT NULL AND weighted_quality IS NOT NULL AND abs(oee-availability*performance*weighted_quality)>1e-10"""),0)
    expect("station_minute_rollup",total("station_month","planned_minutes"),total("resource_shift","planned_minutes"))
    expect("daily_grain",scalar("SELECT count(*) FROM analytics.daily_production"),scalar("SELECT date_diff('day',start_date,end_date)+1 FROM run_manifest"))
    expect("daily_no_negative_stock",scalar("SELECT count(*) FROM analytics.daily_production WHERE ending_wip_units<0 OR ending_fg_units<0"),0)
    for k in ("planned_units","started_units","released_units","scrapped_units","shipped_units"):
        expect("daily_"+k,total("daily_production",k),report["metrics"][k])
    expect("daily_ending_wip",int(scalar("SELECT ending_wip_units FROM analytics.daily_production ORDER BY local_date DESC LIMIT 1")),report["metrics"]["ending_wip_units"])
    expect("daily_ending_fg",int(scalar("SELECT ending_fg_units FROM analytics.daily_production ORDER BY local_date DESC LIMIT 1")),report["metrics"]["ending_finished_goods_units"])
    expect("quality_cohort_balance",scalar("SELECT count(*) FROM analytics.quality_by_sku WHERE started_units<>released_units+scrapped_units+ending_wip_units OR released_units<>first_pass_released_units+recovered_units"),0)
    for a,b in (("ordered_qty","demand_units"),("shipped_qty","shipped_units"),("accepted_qty","received_units"),("open_qty","open_demand_units"),("in_transit_qty","in_transit_units"),("dispatch_revenue_cents","dispatch_revenue_cents")):
        expect("service_"+a,total("customer_service",a),report["metrics"][b])
    expect("order_grain",scalar("SELECT count(*) FROM analytics.order_service"),scalar("SELECT count(*) FROM customer_order_line"))
    expect("otif_eligibility",scalar("SELECT count(*) FROM analytics.order_service WHERE matured<>(delivered_otif IS NOT NULL) OR accepted_by_due>accepted_qty OR dispatched_by_due>shipped_qty"),0)
    expect("material_conservation",scalar("SELECT count(*) FROM analytics.material_balance WHERE opening_qty+supplier_receipt_qty<>raw_closing_qty+wip_closing_qty+incorporated_qty+scrap_qty OR raw_closing_qty<0 OR wip_closing_qty<0"),0)
    expect("maintenance_count",total("maintenance_summary","event_count"),report["metrics"]["maintenance_events"])
    expect("tracked_cost_reconciliation",total("tracked_cost","tracked_cost_cents"),int(scalar("SELECT sum(amount_cents) FROM cost_event")))
    expect("source_unchanged",hashlib.sha256(source.read_bytes()).hexdigest(),digest)
    def query_json(q):
        return json.loads(con.execute("SELECT coalesce(to_json(list(row_data)),'[]') FROM ("+q+") row_data").fetchone()[0])
    summary={
        "source_type":"synthetic","source_sha256":digest,"source_manifest":query_json("SELECT * FROM run_manifest"),
        "passed":all(x["passed"] for x in checks.values()),"checks":checks,
        "station_kpis":query_json("SELECT * FROM analytics.station_month ORDER BY station_id"),
        "quality_by_sku":query_json("SELECT * FROM analytics.quality_by_sku ORDER BY sku"),
        "customer_service":query_json("SELECT * FROM analytics.customer_service ORDER BY customer_id"),
        "plant_service":query_json("""SELECT sum(ordered_qty) demand_units,sum(shipped_qty) shipped_units,sum(accepted_qty) received_units,
          sum(open_qty) open_units,sum(in_transit_qty) in_transit_units,sum(dispatch_revenue_cents) revenue_cents,
          sum(matured_order_lines) matured_lines,sum(otif_order_lines) otif_lines,
          sum(otif_order_lines)::DOUBLE/nullif(sum(matured_order_lines),0) delivery_otif FROM analytics.customer_service"""),
        "tracked_cost":query_json("SELECT cost_type,sum(tracked_cost_cents) cost_cents FROM analytics.tracked_cost GROUP BY cost_type ORDER BY cost_type")
    }
    for view in VIEWS:
        p=str((out/f"{view}.csv").resolve()).replace("'","''")
        con.execute(f"COPY (SELECT * FROM analytics.{view} ORDER BY ALL) TO '{p}' (FORMAT CSV, HEADER TRUE)")
    con.close()
    (out/"analytics_validation.json").write_text(json.dumps(summary,indent=2,sort_keys=True)+"\n")
    print(json.dumps(summary,indent=2,sort_keys=True))
    if not summary["passed"]: raise SystemExit(1)

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--source",type=Path,required=True)
    ap.add_argument("--baseline-report",type=Path,required=True)
    ap.add_argument("--out",type=Path,default=ROOT/"build"/"analytics")
    a=ap.parse_args()
    build(a.source,a.baseline_report,a.out)
