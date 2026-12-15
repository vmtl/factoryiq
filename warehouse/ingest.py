"""Build immutable bronze snapshot from pinned, validated workflow artifacts."""
import argparse
import hashlib
import json
from pathlib import Path
import duckdb

PILOT=["material_supplier","product","material","bom","work_center","resource","routing","employee","customer","run_manifest","shift_calendar","customer_order_line","work_order","unit","production_event","resource_state_event","material_lot","material_movement","quality_event","finished_goods_movement","shipment_line","shipment_serial","receipt_ack","telemetry","cost_event","supplier_purchase_order","maintenance_event"]
FINANCE=["unit_cost","payroll_day","fixed_overhead_day","fixed_allocation_event"]

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def quoted(p):
    return str(p.resolve()).replace("'","''")

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--pilot",type=Path,required=True)
    ap.add_argument("--finance",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--annual-root",type=Path,help="Validated full-year workflow snapshot (separate from December)")
    a=ap.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    pilot_report=json.loads((a.pilot/"validation.json").read_text())
    finance_report=json.loads((a.finance/"finance_validation.json").read_text())
    if not pilot_report["passed"] or not finance_report["passed"]: raise ValueError("Input artifact failed validation")
    if a.annual_root:
        if a.pilot.resolve()!=(a.annual_root/"production").resolve() or a.finance.resolve()!=(a.annual_root/"finance").resolve():
            raise ValueError("Annual sources must come from same artifact root")
        for filename in ("analytics/analytics_validation.json","monthly_validation.json"):
            if not json.loads((a.annual_root/filename).read_text())["passed"]:
                raise ValueError(f"Annual input failed validation: {filename}")
        if finance_report["scenario_id"]!="annual_baseline" or not all(pilot_report.get("annual_checks",{}).values()) or len(pilot_report.get("annual_checks",{}))!=5:
            raise ValueError("Expected validated annual baseline")
    elif finance_report["scenario_id"]=="annual_baseline":
        raise ValueError("Annual source requires --annual-root for correct lineage")
    db=a.out/"factoryiq.duckdb"
    if db.exists(): raise FileExistsError("Use a new output directory; bronze snapshots are not overwritten")
    con=duckdb.connect(str(db))
    con.execute("SET TimeZone='UTC'")
    con.execute("CREATE SCHEMA bronze")
    finance_db=a.finance/"factoryiq_finance.duckdb"
    con.execute(f"ATTACH '{quoted(finance_db)}' AS verified (READ_ONLY)")
    manifest={"source_type":"synthetic","pilot_workflow_run":49553803965,"finance_workflow_run":49569282706,
      "finance_db_sha256":sha(finance_db),"pilot_report_sha256":sha(a.pilot/"validation.json"),
      "finance_report_sha256":sha(a.finance/"finance_validation.json"),"tables":{}}
    if a.annual_root:
        manifest.update(pilot_workflow_run=49606411563,finance_workflow_run=49606411563,
                        source_scope="annual_2025",
                        monthly_report_sha256=sha(a.annual_root/"monthly_validation.json"),
                        analytics_report_sha256=sha(a.annual_root/"analytics/analytics_validation.json"))
    else:
        manifest["source_scope"]="december_2025_pilot"
    for name in PILOT:
        path=a.pilot/"parquet"/f"{name}.parquet"
        con.execute(f"CREATE TABLE bronze.{name} AS SELECT * FROM read_parquet('{quoted(path)}')")
        # Compare exact multiset with the independently validated finance database's source tables.
        delta=con.execute(f"SELECT count(*) FROM ((SELECT * FROM bronze.{name} EXCEPT ALL SELECT * FROM verified.main.{name}) UNION ALL (SELECT * FROM verified.main.{name} EXCEPT ALL SELECT * FROM bronze.{name}))").fetchone()[0]
        if delta: raise ValueError(f"Source artifact mismatch: {name} {delta}")
        manifest["tables"][name]={"rows":con.execute(f"SELECT count(*) FROM bronze.{name}").fetchone()[0],"source_sha256":sha(path),"parity_violations":delta}
    for name in FINANCE:
        con.execute(f"CREATE TABLE bronze.fin_{name} AS SELECT * FROM verified.finance.{name}")
        manifest["tables"][f"fin_{name}"]={"rows":con.execute(f"SELECT count(*) FROM bronze.fin_{name}").fetchone()[0],"source_relation":f"verified.finance.{name}"}
    run=con.execute("SELECT run_id,scenario_id,source_type FROM bronze.run_manifest").fetchall()
    if run!=[(finance_report["run_id"],finance_report["scenario_id"],"synthetic")]: raise ValueError("Run manifest mismatch")
    con.execute("DETACH verified")
    con.close()
    (a.out/"ingestion_manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
    print("Bronze loaded:",len(manifest["tables"]),"tables;",sum(t["rows"] for t in manifest["tables"].values()),"rows")

if __name__=="__main__": main()
