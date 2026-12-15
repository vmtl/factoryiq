"""Combine validated counterfactual summaries without claiming causal certainty."""
import argparse
import csv
import json
from pathlib import Path

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--inputs",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    a=ap.parse_args()
    reports=[json.loads(p.read_text()) for p in a.inputs.rglob("scenario_summary.json")]
    by={r["scenario"]:r for r in reports}
    if len(reports)!=3 or set(by)!={"control_80","buffer_84","buffer_88"} or not all(r["passed"] for r in reports):
        raise ValueError("Missing or invalid scenario")
    if len({r["source_sha256"] for r in reports})!=1 or len({r["production"]["demand_units"] for r in reports})!=1:
        raise ValueError("Unmatched source or demand")
    control=by["control_80"]
    rows=[]
    for r in sorted(reports,key=lambda x:x["daily_plan"]):
        s,p,f=r["service"],r["production"],r["ledger"]
        rows.append({"scenario":r["scenario"],"daily_plan":r["daily_plan"],"demand_units":p["demand_units"],
           "released_units":p["released_units"],"shipped_units":p["shipped_units"],"scrapped_units":p["scrapped_units"],
           "dispatch_fill_rate":p["shipped_units"]/p["demand_units"],"delivery_otif":s["delivery_otif"],
           "matured_order_lines":s["matured_lines"],"otif_order_lines":s["otif_lines"],"open_demand_units":p["open_demand_units"],
           "closing_fg_units":p["ending_finished_goods_units"],"closing_wip_units":p["ending_wip_units"],
           "closing_inventory_cents":f["closing_raw_cents"]+f["ending_wip_cents"]+f["ending_fg_cents"],
           "opening_raw_cents":f["opening_raw_cents"],"revenue_cents":f["revenue_cents"],
           "modeled_plant_operating_surplus_cents":f["modeled_plant_operating_surplus_cents"],
           "otif_delta_pp":100*(s["delivery_otif"]-control["service"]["delivery_otif"]),
           "surplus_delta_cents":f["modeled_plant_operating_surplus_cents"]-control["ledger"]["modeled_plant_operating_surplus_cents"]})
    a.out.mkdir(parents=True,exist_ok=True)
    with (a.out/"comparison.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    result={"passed":True,"source_type":"synthetic","rows":rows,
      "limitations":"Fixed exact demand; plan-dependent procurement and opening stock. Shared seed does not match every endogenous failure or quality draw. Single realization, no investment or real-world causal claim."}
    (a.out/"comparison.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
if __name__=="__main__": main()
