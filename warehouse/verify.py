"""Cross-layer validation and export against the pinned prior implementations."""
import argparse
import hashlib
import json
import tempfile
from pathlib import Path
import duckdb

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--finance",type=Path,required=True)
    a=ap.parse_args()
    manifest=json.loads((a.out/"ingestion_manifest.json").read_text())
    src=a.finance/"factoryiq_finance.duckdb"
    before=hashlib.sha256(src.read_bytes()).hexdigest()
    if before!=manifest["finance_db_sha256"]: raise ValueError("Input changed")
    con=duckdb.connect(str(a.out/"factoryiq.duckdb"))
    con.execute("SET TimeZone='UTC'")
    reference=duckdb.connect(str(src),read_only=True)
    reference.execute("SET TimeZone='UTC'")
    tmp=tempfile.TemporaryDirectory()
    checks={}
    def compare(name,left,right):
        if right.startswith('verified.'):
            relation=right.removeprefix('verified.')
            path=str(Path(tmp.name)/f'{name}.parquet').replace("'","''")
            reference.execute(f"COPY (SELECT * FROM {relation}) TO '{path}' (FORMAT PARQUET)")
            right=f"read_parquet('{path}')"
        n=con.execute(f"SELECT count(*) FROM ((SELECT * FROM {left} EXCEPT ALL SELECT * FROM {right}) UNION ALL (SELECT * FROM {right} EXCEPT ALL SELECT * FROM {left}))").fetchone()[0]
        checks[name]={"passed":n==0,"violations":n}
    for table in manifest["tables"]:
        compare("silver_"+table,f"silver.stg_{table}",f"bronze.{table}")
    for name in ["resource_shift","station_month","quality_by_sku","daily_production","order_service","customer_service","material_balance","maintenance_summary","tracked_cost"]:
        compare("gold_"+name,f"gold.mart_{name}",f"verified.analytics.{name}")
    for name in ("raw_inventory","sku_margin","plant_statement"):
        compare("gold_fin_"+name,f"gold.mart_fin_{name}",f"verified.finance.{name}")
    if manifest.get("source_scope")=="annual_2025":
        compare("gold_monthly_plant","gold.mart_monthly_plant","verified.annual.monthly_plant")
        compare("gold_monthly_station","gold.mart_monthly_station","verified.annual.monthly_station")
        for relation,expected in [("mart_monthly_plant",12),("mart_monthly_station",84),("mart_daily_production",365)]:
            actual=con.execute(f"SELECT count(*) FROM gold.{relation}").fetchone()[0]
            checks["annual_grain_"+relation]={"passed":actual==expected,"actual":actual,"expected":expected}
    reference.close()
    tmp.cleanup()
    checks["source_unchanged"]={"passed":hashlib.sha256(src.read_bytes()).hexdigest()==before}
    exports=a.out/"gold"; exports.mkdir(exist_ok=True)
    gold={}
    for (name,) in con.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='gold' ORDER BY table_name").fetchall():
        gold[name]=con.execute(f"SELECT count(*) FROM gold.{name}").fetchone()[0]
        p=str((exports/f"{name}.parquet").resolve()).replace("'","''")
        con.execute(f"COPY (SELECT * FROM gold.{name} ORDER BY ALL) TO '{p}' (FORMAT PARQUET,COMPRESSION ZSTD)")
    con.close()
    result={"passed":all(x["passed"] for x in checks.values()),"checks":checks,"bronze_tables":len(manifest["tables"]),"gold_tables":gold,
     "bronze_rows":sum(x["rows"] for x in manifest["tables"].values()),"source_type":"synthetic","source_scope":manifest.get("source_scope")}
    (a.out/"warehouse_validation.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(json.dumps(result,indent=2,sort_keys=True))
    if not result["passed"]: raise SystemExit(1)

if __name__=="__main__": main()
