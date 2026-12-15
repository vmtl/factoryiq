"""Held-out weekly inventory replay on fixed orders; not the minute-level factory engine."""
import argparse
import csv
import hashlib
import json
from collections import defaultdict
from datetime import date,timedelta
from fractions import Fraction
from pathlib import Path
import duckdb
from planning import plan_week,settle

ROOT=Path(__file__).resolve().parents[1]

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read_csv(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))

def export(path,rows):
    with path.open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--warehouse",type=Path,required=True)
    ap.add_argument("--forecast",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    a=ap.parse_args(); cfg=ROOT/"config/inventory_study.json"
    c=json.loads(cfg.read_text())
    fw=json.loads((a.forecast/"forecast_report.json").read_text())
    wr=json.loads((a.warehouse/"warehouse_validation.json").read_text())
    db=a.warehouse/"factoryiq.duckdb"
    before=sha(db)
    checks={}
    def check(name,value):
        checks[name]=bool(value)
        if not value: raise ValueError(f"Failed: {name}")
    check("validated_same_source",fw["passed"] and wr["passed"] and wr["source_scope"]=="annual_2025" and fw["source_workflow_run"]==c["annual_warehouse_run"] and fw["source_db_sha256"]==before)
    check("selected_forecast",fw["selected_method"]=="fixed_plan_reference")
    rows=[r for r in read_csv(a.forecast/"backtest.csv") if r["split"]=="test" and r["method"]==fw["selected_method"]]
    weeks=sorted({r["week_start"] for r in rows}); skus=sorted(c["fixed_daily_starts_80"])
    lookup={(r["week_start"],r["sku"]):r for r in rows}
    check("holdout_grain",len(weeks)==13 and len(rows)==len(lookup)==78 and {r["sku"] for r in rows}==set(skus) and weeks[0]==fw["test_range"][0] and weeks[-1]==fw["test_range"][-1])
    cutoff=weeks[0]; end=(date.fromisoformat(weeks[-1])+timedelta(days=7)).isoformat()
    calibration=read_csv(a.forecast/"buffer_calibration.csv")
    buffers={(r["sku"],r["policy"]):int(r["buffer_units"]) for r in calibration}
    check("validation_calibration",len(calibration)==len(buffers)==12 and all(r["method"]==fw["selected_method"] and int(r["validation_observations"])==fw["validation_weeks"] for r in calibration))
    con=duckdb.connect(str(db),read_only=True);con.execute("SET TimeZone='UTC'")
    source=con.execute("SELECT run_id,scenario_id,source_type FROM silver.stg_run_manifest").fetchall()
    check("source_run",source==[(fw["source_run_id"],"annual_baseline","synthetic")])
    # Explicitly exclude all future events when calculating opening state and yields.
    opening=con.execute("""
    WITH ordered AS (
        SELECT sku,sum(ordered_qty) qty FROM silver.stg_customer_order_line
        WHERE CAST(timezone('America/Chicago',order_utc) AS DATE) < ?::DATE GROUP BY sku
    ), shipped AS (
        SELECT sku,sum(shipped_qty) qty FROM silver.stg_shipment_line
        WHERE CAST(timezone('America/Chicago',dispatch_utc) AS DATE) < ?::DATE GROUP BY sku
    ), moves AS (
        SELECT u.sku,count(*) FILTER(WHERE f.to_state='PACKED') released,
               count(*) FILTER(WHERE f.to_state='SHIPPED') dispatched,
               count(*) FILTER(WHERE f.to_state='SCRAP') scrapped,
               count(*) FILTER(WHERE f.to_state='WIP') started
        FROM silver.stg_finished_goods_movement f JOIN silver.stg_unit u USING(run_id,scenario_id,serial_id)
        WHERE CAST(timezone('America/Chicago',f.event_utc) AS DATE) < ?::DATE GROUP BY u.sku
    )
    SELECT p.sku,p.family,coalesce(m.released,0)-coalesce(m.dispatched,0) fg,
           coalesce(o.qty,0)-coalesce(s.qty,0) backlog,
           coalesce(m.released,0),coalesce(m.scrapped,0),
           coalesce(m.started,0)-coalesce(m.released,0)-coalesce(m.scrapped,0) wip
    FROM silver.stg_product p LEFT JOIN ordered o USING(sku) LEFT JOIN shipped s USING(sku)
    LEFT JOIN moves m USING(sku) ORDER BY sku
    """,[cutoff,cutoff,cutoff]).fetchall()
    stock={s:int(fg) for s,f,fg,b,g,l,w in opening}
    backlog={s:int(b) for s,f,fg,b,g,l,w in opening}
    yields={s:Fraction(int(g),int(g+l)) for s,f,fg,b,g,l,w in opening}
    families={s:f for s,f,fg,b,g,l,w in opening}
    wip=sum(w for s,f,fg,b,g,l,w in opening)
    prior=con.execute("SELECT ending_fg_units,ending_wip_units FROM gold.mart_daily_production WHERE local_date=?::DATE-1",[cutoff]).fetchone()
    check("opening_state_reconciles",sum(stock.values())==prior[0] and wip==prior[1] and all(v>=0 for v in list(stock.values())+list(backlog.values())) and all(0<y<=1 for y in yields.values()))
    actuals=con.execute("""
        SELECT CAST(date_trunc('week',timezone('America/Chicago',order_utc)) AS VARCHAR) week_start,sku,sum(ordered_qty)
        FROM silver.stg_customer_order_line WHERE CAST(timezone('America/Chicago',order_utc) AS DATE)>=?::DATE
        AND CAST(timezone('America/Chicago',order_utc) AS DATE)<?::DATE GROUP BY ALL
    """,[cutoff,end]).fetchall()
    actual={(w[:10],s):int(q) for w,s,q in actuals}
    check("exact_holdout_orders",len(actual)==78 and all(actual[k]==int(r["actual_units"]) for k,r in lookup.items()) and sum(actual.values())==5214)
    station_counts=con.execute("SELECT station_id,resource_count FROM silver.stg_work_center").fetchall()
    budgets={k:int(n*c["workdays_per_week"]*c["planned_minutes_per_resource_day"]*c["station_budget_fraction"]) for k,n in station_counts}
    route_data=con.execute("SELECT family,station_id,standard_minutes FROM silver.stg_routing").fetchall()
    routes={s:{k:int(m) for f,k,m in route_data if f==families[s]} for s in skus}
    check("route_minutes",all(m==int(m) and m>0 for f,k,m in route_data) and all(routes[s] and set(routes[s])<=set(budgets) for s in skus))
    con.close()
    fixed={p:{sku:c["fixed_daily_starts_"+p[-2:]][sku]*c["workdays_per_week"] for sku in skus} for p in ("fixed_80","fixed_88")}
    detail=[]; weekly=[]; station=[]; summary=[]; economics=[]
    for policy in c["policies"]:
        fg=dict(stock); bl=dict(backlog)
        for week in weeks:
            fc={s:float(lookup[week,s]["forecast_units"]) for s in skus}
            b={s:buffers[s,"residual_q80"] if policy=="net_q80" else buffers[s,"residual_q90"] if policy=="net_q90" else 0 for s in skus}
            req,alloc,mins=plan_week(policy,fg,bl,fc,b,yields,routes,budgets,c["weekly_start_cap"],c["finished_goods_pre_dispatch_cap"],fixed)
            batch=[]
            for sku in skus:
                # Actuals are first supplied to settlement, after the plan has been allocated.
                settled=settle(fg[sku],bl[sku],actual[week,sku],alloc[sku],yields[sku])
                row={"policy":policy,"week_start":week,"sku":sku,"source_type":"synthetic",
                    "opening_fg":fg[sku],"opening_backlog":bl[sku],"forecast_units":fc[sku],"buffer_units":b[sku],
                    "requested_starts":req[sku],"allocated_starts":alloc[sku],"actual_demand":actual[week,sku],**settled}
                batch.append(row);detail.append(row)
                fg[sku]=settled["ending_fg"];bl[sku]=settled["ending_backlog"]
            totals={k:sum(r[k] for r in batch) for k in ("opening_fg","opening_backlog","requested_starts","allocated_starts","actual_demand","released_units","unreleased_proxy_units","pre_dispatch_fg","prior_backlog_shipped","current_demand_shipped","shipped_units","ending_fg","ending_backlog")}
            weekly.append({"policy":policy,"week_start":week,**totals})
            station.extend({"policy":policy,"week_start":week,"station_id":k,"planned_standard_minutes":mins[k],"budget_minutes":budgets[k],"budget_utilization":mins[k]/budgets[k]} for k in sorted(budgets))
        w=[r for r in weekly if r["policy"]==policy]
        starts=sum(r["allocated_starts"] for r in w); releases=sum(r["released_units"] for r in w)
        shipped=sum(r["shipped_units"] for r in w); same=sum(r["current_demand_shipped"] for r in w)
        fg_weeks=sum(r["ending_fg"] for r in w); bl_weeks=sum(r["ending_backlog"] for r in w)
        summary.append({"policy":policy,"opening_fg":sum(stock.values()),"opening_backlog":sum(backlog.values()),
            "test_demand":sum(actual.values()),"requested_starts":sum(r["requested_starts"] for r in w),"allocated_starts":starts,
            "released_units":releases,"unreleased_proxy_units":starts-releases,"shipped_units":shipped,
            "current_demand_same_week_shipped":same,"same_week_unit_dispatch_pct":100*same/sum(actual.values()),
            "ending_fg":w[-1]["ending_fg"],"ending_backlog":w[-1]["ending_backlog"],
            "fg_unit_weeks":fg_weeks,"backlog_unit_weeks":bl_weeks,
            "peak_pre_dispatch_fg":max(r["pre_dispatch_fg"] for r in w),
            "peak_weekly_starts":max(r["allocated_starts"] for r in w)})
        for penalty in c["backlog_penalty_cents_per_unit_week"]:
            economics.append({"policy":policy,"holding_cents_per_unit_week":c["holding_cost_cents_per_unit_week"],
                              "backlog_penalty_cents_per_unit_week":penalty,"holding_proxy_cents":fg_weeks*c["holding_cost_cents_per_unit_week"],
                              "backlog_proxy_cents":bl_weeks*penalty,
                              "total_proxy_cents":fg_weeks*c["holding_cost_cents_per_unit_week"]+bl_weeks*penalty})
    check("detail_grain",len(detail)==len(c["policies"])*78==len({(r["policy"],r["week_start"],r["sku"]) for r in detail}))
    check("same_demand",all(r["actual_demand"]==actual[r["week_start"],r["sku"]] for r in detail))
    check("start_caps",all(r["allocated_starts"]<=c["weekly_start_cap"] and r["allocated_starts"]<=r["requested_starts"] for r in weekly))
    check("storage_caps",all(r["opening_fg"]+r["allocated_starts"]<=c["finished_goods_pre_dispatch_cap"] and r["pre_dispatch_fg"]<=c["finished_goods_pre_dispatch_cap"] for r in weekly))
    check("station_budgets",all(r["planned_standard_minutes"]<=r["budget_minutes"] for r in station))
    check("balances",all(r["opening_fg"]+r["released_units"]==r["shipped_units"]+r["ending_fg"] and r["opening_backlog"]+r["actual_demand"]==r["shipped_units"]+r["ending_backlog"] and r["released_units"]+r["unreleased_proxy_units"]==r["allocated_starts"] and min(r["ending_fg"],r["ending_backlog"])==0 for r in detail))
    idx={(r["policy"],r["week_start"],r["sku"]):r for r in detail}
    check("inventory_carryover",all(idx[p,w2,s]["opening_fg"]==idx[p,w1,s]["ending_fg"] and idx[p,w2,s]["opening_backlog"]==idx[p,w1,s]["ending_backlog"] for p in c["policies"] for w1,w2 in zip(weeks,weeks[1:]) for s in skus))
    check("common_opening_state",all(idx[p,weeks[0],s]["opening_fg"]==stock[s] and idx[p,weeks[0],s]["opening_backlog"]==backlog[s] for p in c["policies"] for s in skus))
    check("horizon_conservation",all(r["opening_fg"]+r["released_units"]==r["shipped_units"]+r["ending_fg"] and r["opening_backlog"]+r["test_demand"]==r["shipped_units"]+r["ending_backlog"] for r in summary))
    check("source_unchanged",sha(db)==before)
    result={"passed":all(checks.values()),"checks":checks,"source_type":"synthetic",
            "warehouse_db_sha256":before,"forecast_report_sha256":sha(a.forecast/"forecast_report.json"),
            "config_sha256":sha(cfg),"holdout_week_starts":[weeks[0],weeks[-1]],
            "demand_units":sum(actual.values()),"opening_fg_by_sku":stock,"opening_backlog_by_sku":backlog,
            "opening_wip_excluded":wip,"historical_completion_yield_by_sku":{s:float(y) for s,y in yields.items()},
            "station_budgets":budgets,"summary":summary,"cost_sensitivity":economics,
            "limitations":"Weekly aggregate dispatch proxy, not OTIF or a minute-level plant replay. Fixed prior completion yield with conservative rounding; no WIP carryover, materials, supplier lead times, downtime, order-line timing, cash, or actual cost. Assumed capacity, reserve and illustrative holding/backlog charges. Greedy heuristic, not global optimum."}
    a.out.mkdir(parents=True,exist_ok=False)
    for filename,data in [("sku_week.csv",detail),("policy_week.csv",weekly),("station_plan.csv",station),("policy_summary.csv",summary),("cost_sensitivity.csv",economics)]:
        export(a.out/filename,data)
    (a.out/"config.json").write_bytes(cfg.read_bytes())
    (a.out/"inventory_report.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(json.dumps(result,indent=2,sort_keys=True))

if __name__=="__main__":
    main()
