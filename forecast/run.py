"""Reproducible weekly demand backtest and availability-target sensitivity."""
import argparse
import csv
import hashlib
import json
from datetime import date,timedelta
from pathlib import Path
import duckdb
from models import METHODS,predict,metrics,select_method,residual_buffer,coverage_target

ROOT=Path(__file__).resolve().parents[1]

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def dump(path,obj):
    path.write_text(json.dumps(obj,indent=2,sort_keys=True)+"\n")

def export(path,rows):
    if not rows:
        raise ValueError(f"No rows for {path}")
    with path.open("w",newline="") as handle:
        writer=csv.DictWriter(handle,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def policy_summary(rows):
    actual=sum(r["actual_units"] for r in rows)
    shortage=sum(r["shortfall_units"] for r in rows)
    return {"observations":len(rows),"actual_units":actual,
            "covered_sku_weeks":sum(r["covered"] for r in rows),
            "coverage_pct":100*sum(r["covered"] for r in rows)/len(rows),
            "shortfall_units":shortage,"excess_units":sum(r["excess_units"] for r in rows),
            "target_units":sum(r["target_units"] for r in rows),
            "demand_coverage_pct":100*(actual-shortage)/actual if actual else None}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--source",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    a=ap.parse_args()
    config_path=ROOT/"config/demand_forecast.json"
    c=json.loads(config_path.read_text())
    if tuple(c["methods"])!=METHODS or not 0<c["alpha"]<=1:
        raise ValueError("Unexpected method configuration")
    source=a.source.resolve()
    report=json.loads((source/"warehouse_validation.json").read_text())
    manifest=json.loads((source/"ingestion_manifest.json").read_text())
    if not report["passed"] or report["source_scope"]!=c["source_scope"] or manifest["source_scope"]!=c["source_scope"]:
        raise ValueError("Expected validated annual warehouse")
    if manifest["pilot_workflow_run"]!=49606411563 or manifest["finance_workflow_run"]!=49606411563:
        raise ValueError("Unexpected upstream workflow")
    db=source/"factoryiq.duckdb"
    before=sha(db)
    conn=duckdb.connect(str(db),read_only=True)
    conn.execute("SET TimeZone='UTC'")
    provenance=conn.execute("SELECT run_id,scenario_id,source_type,CAST(start_date AS VARCHAR),CAST(end_date AS VARCHAR) FROM silver.stg_run_manifest").fetchall()
    if len(provenance)!=1 or tuple(provenance[0][1:])!=(c["source_scenario"],c["source_type"],c["history_start"],c["history_end"]):
        raise ValueError("Unexpected source run")
    run_id=provenance[0][0]
    def totals(relation):
        return conn.execute(f"SELECT count(*),sum(ordered_qty) FROM {relation}").fetchone()
    order_lines,annual_demand=totals("silver.stg_customer_order_line")
    gold_lines,gold_demand=totals("gold.mart_order_service")
    sql=(ROOT/"forecast/weekly_demand.sql").read_text()
    records=conn.execute(sql).fetchall()
    conn.close()
    weekly=[{"run_id":run_id,"scenario_id":c["source_scenario"],"source_type":"synthetic",
            "week_start":w.isoformat(),"sku":sku,"family":family,"observed_days":days,
            "ordered_units":units,"order_lines":lines,"complete_week":days==7}
            for w,sku,family,days,units,lines in records]
    skus=sorted(c["nominal_daily_plan"])
    all_weeks=sorted({r["week_start"] for r in weekly})
    complete=sorted({r["week_start"] for r in weekly if r["complete_week"]})
    initial=c["initial_training_weeks"]
    valid=c["validation_weeks"]
    split_at=initial+valid
    expected=split_at+c["test_weeks"]
    checks={}
    def check(name,passed):
        checks[name]=bool(passed)
        if not passed:
            raise ValueError(f"Validation failed: {name}")
    check("validated_source_totals",(order_lines,annual_demand)==(gold_lines,gold_demand)==(1566,20995))
    check("weekly_demand_reconciles",sum(r["ordered_units"] for r in weekly)==annual_demand)
    check("weekly_line_count_reconciles",sum(r["order_lines"] for r in weekly)==order_lines)
    check("calendar_coverage",len(all_weeks)==53 and len(complete)==expected==51)
    check("dense_week_sku_grain",len(weekly)==len(all_weeks)*len(skus)==len({(r["week_start"],r["sku"]) for r in weekly}))
    check("complete_sku_catalog",{r["sku"] for r in weekly}==set(skus))
    check("calendar_days",all(sum(r["observed_days"] for r in weekly if r["sku"]==sku)==365 for sku in skus))
    check("week_contiguity",all(date.fromisoformat(b)-date.fromisoformat(a)==timedelta(days=7) for a,b in zip(all_weeks,all_weeks[1:])))
    lookup={(r["week_start"],r["sku"]):r["ordered_units"] for r in weekly}
    history={sku:[lookup[w,sku] for w in complete] for sku in skus}
    rows=[]
    for i in range(initial,len(complete)):
        for sku in skus:
            h=history[sku][:i]
            actual=history[sku][i]
            fixed=c["nominal_daily_plan"][sku]*c["fixed_reference_workdays"]
            for method in METHODS:
                forecast=predict(method,h,fixed,c["alpha"])
                rows.append({"run_id":run_id,"scenario_id":c["source_scenario"],"source_type":"synthetic",
                    "week_start":complete[i],"last_observed_week":complete[i-1],
                    "history_weeks":i,"split":"validation" if i<split_at else "test",
                    "sku":sku,"method":method,"actual_units":actual,"forecast_units":forecast,
                    "error_units":forecast-actual})
    check("backtest_grain",len(rows)==(valid+c["test_weeks"])*len(skus)*len(METHODS)==len({(r["week_start"],r["sku"],r["method"]) for r in rows}))
    check("strict_as_of",all(r["last_observed_week"]<r["week_start"] and date.fromisoformat(r["week_start"])-date.fromisoformat(r["last_observed_week"])==timedelta(days=7) for r in rows))
    check("actuals_align",all(r["actual_units"]==lookup[r["week_start"],r["sku"]] for r in rows))
    winner,scores=select_method(rows)
    # Explicitly check selection is unchanged when all test outcomes are replaced.
    contaminated=[dict(r,actual_units=999999) if r["split"]=="test" else r for r in rows]
    check("test_outcomes_excluded_from_selection",select_method(contaminated)==(winner,scores))
    check("historical_prefix_only",all(predict(r["method"],history[r["sku"]][:r["history_weeks"]],c["nominal_daily_plan"][r["sku"]]*c["fixed_reference_workdays"],c["alpha"])==r["forecast_units"] for r in rows))
    summaries=[]
    for split in ("validation","test"):
        for method in METHODS:
            subset=[r for r in rows if r["split"]==split and r["method"]==method]
            for sku in ["ALL",*skus]:
                group=subset if sku=="ALL" else [r for r in subset if r["sku"]==sku]
                summaries.append({"split":split,"method":method,"sku":sku,
                                  "selected_on_validation":method==winner,**metrics(group)})
    check("evaluation_counts",all(r["observations"]==(valid if r["split"]=="validation" else c["test_weeks"])*(len(skus) if r["sku"]=="ALL" else 1) for r in summaries))
    calibrations=[]
    for sku in skus:
        calibration=[r for r in rows if r["split"]=="validation" and r["method"]==winner and r["sku"]==sku]
        for q in c["buffer_quantiles"]:
            calibrations.append({"sku":sku,"method":winner,"policy":f"residual_q{int(q*100)}",
                                 "quantile":q,"validation_observations":len(calibration),
                                 "buffer_units":residual_buffer(calibration,q)})
    check("calibration_only",all(r["validation_observations"]==valid for r in calibrations))
    policy=[]
    for r in rows:
        if r["split"]!="test" or r["method"]!=winner:
            continue
        options=[("unbuffered",0)]+[(x["policy"],x["buffer_units"]) for x in calibrations if x["sku"]==r["sku"]]
        for name,buffer in options:
            policy.append({"week_start":r["week_start"],"sku":r["sku"],"method":winner,"policy":name,
                           "actual_units":r["actual_units"],"forecast_units":r["forecast_units"],
                           "buffer_units":buffer,**coverage_target(r["forecast_units"],buffer,r["actual_units"])})
    check("policy_grain",len(policy)==c["test_weeks"]*len(skus)*(1+len(c["buffer_quantiles"]))==len({(r["week_start"],r["sku"],r["policy"]) for r in policy}))
    check("policy_balance",all(r["target_units"]==r["actual_units"]+r["excess_units"]-r["shortfall_units"] for r in policy))
    psummary=[]
    for p in ["unbuffered"]+[f"residual_q{int(q*100)}" for q in c["buffer_quantiles"]]:
        psummary.append({"policy":p,**policy_summary([r for r in policy if r["policy"]==p])})
    check("buffer_tradeoff",all(a["shortfall_units"]>=b["shortfall_units"] and a["excess_units"]<=b["excess_units"] for a,b in zip(psummary,psummary[1:])))
    check("source_db_unchanged",sha(db)==before)
    a.out.mkdir(parents=True,exist_ok=False)
    export(a.out/"weekly_demand.csv",weekly)
    export(a.out/"backtest.csv",rows)
    export(a.out/"forecast_metrics.csv",summaries)
    export(a.out/"buffer_calibration.csv",calibrations)
    export(a.out/"availability_targets.csv",policy)
    export(a.out/"availability_summary.csv",psummary)
    result={"passed":all(checks.values()),"checks":checks,"source_type":"synthetic",
            "source_scope":c["source_scope"],"source_run_id":run_id,
            "source_workflow_run":c["source_workflow_run"],"source_artifact_id":c["source_artifact_id"],
            "source_db_sha256":before,"config_sha256":sha(config_path),
            "all_order_units":annual_demand,"all_order_lines":order_lines,
            "complete_week_units":sum(r["ordered_units"] for r in weekly if r["complete_week"]),
            "excluded_partial_week_units":sum(r["ordered_units"] for r in weekly if not r["complete_week"]),
            "complete_weeks":len(complete),"training_weeks":initial,"validation_weeks":valid,"test_weeks":c["test_weeks"],
            "training_range":[complete[0],complete[initial-1]],
            "validation_range":[complete[initial],complete[split_at-1]],
            "test_range":[complete[split_at],complete[-1]],"selected_method":winner,
            "validation_wape_pct":scores,
            "aggregate_metrics":[r for r in summaries if r["sku"]=="ALL"],
            "availability_summary":psummary,"calibration":calibrations,
            "limitations":"Synthetic demand is based on nominal plan, no empirical seasonality or external demand. Weekly rolling one-step evaluation, not a multistep forecast. Coverage proxy assumes target units available, no inventory carryover, capacity, yield, cost, or lead time; not OTIF or actual inventory optimization."}
    dump(a.out/"forecast_report.json",result)
    (a.out/"config.json").write_bytes(config_path.read_bytes())
    print(json.dumps(result,indent=2,sort_keys=True))

if __name__=="__main__":
    main()
