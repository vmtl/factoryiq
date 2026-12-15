"""One continuous 2025 production history, separate from December pilot."""
import argparse
import gc
import hashlib
import importlib.util
import json
import shutil
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from pilot import simulate, write_database, CONFIG
from validate_pilot import validate

def load_module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def fingerprint(rows):
    result={}
    for name,records in sorted(rows.items()):
        h=hashlib.sha256()
        for record in records:
            h.update(repr(record).encode()); h.update(b"\n")
        result[name]={"rows":len(records),"sha256":h.hexdigest()}
    return result

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--out",type=Path,default=ROOT/"build/annual")
    a=ap.parse_args(); out=a.out.resolve()
    if out.exists(): raise FileExistsError("Use a new annual output directory")
    config=out/"config"; config.mkdir(parents=True)
    for name in CONFIG: shutil.copyfile(ROOT/"config"/name,config/name)
    design=json.loads((config/"factory_design.json").read_text())
    design["facility"]["pilot_start"]="2025-01-01"
    design["facility"]["pilot_end"]="2025-12-31"
    (config/"factory_design.json").write_text(json.dumps(design,indent=2)+"\n")
    policy=json.loads((config/"pilot_policy.json").read_text())
    policy.update(seed=20250101,scenario_id="annual_baseline")
    (config/"pilot_policy.json").write_text(json.dumps(policy,indent=2)+"\n")
    production=out/"production"
    rows=simulate(config_dir=config)
    expected=fingerprint(rows)
    con=write_database(rows,production,bulk=True)
    report=validate(con)
    # Bulk insertion must preserve every table count and original constraints.
    persisted={name:con.execute(f"SELECT count(*) FROM {name}").fetchone()[0] for name in expected}
    con.close()
    del rows; gc.collect()
    replay=fingerprint(simulate(config_dir=config))
    report["annual_checks"]={
      "deterministic_replay":replay==expected,
      "bulk_row_counts":all(persisted[n]==v["rows"] for n,v in expected.items()),
      "full_year_shifts":expected["shift_calendar"]["rows"]==522,
      "annual_plan":report["metrics"]["planned_units"]==20880,
      "unit_conservation":report["metrics"]["started_units"]==report["metrics"]["released_units"]+report["metrics"]["scrapped_units"]+report["metrics"]["ending_wip_units"]}
    report["passed"]=report["passed"] and all(report["annual_checks"].values())
    (production/"validation.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    (out/"replay_fingerprints.json").write_text(json.dumps(expected,indent=2,sort_keys=True)+"\n")
    print(json.dumps(report,indent=2,sort_keys=True),flush=True)
    if not report["passed"]: raise SystemExit(1)
    analytics=load_module("annual_analytics",ROOT/"analytics/build.py")
    analytics.build(production/"factoryiq.duckdb",production/"validation.json",out/"analytics")
    finance=load_module("annual_finance",ROOT/"finance/build.py")
    finance.build(out/"analytics/factoryiq_analytics.duckdb",out/"analytics/analytics_validation.json",out/"finance",config_dir=config,bulk=True)
    from monthly import build_monthly
    build_monthly(out)

if __name__=="__main__": main()
