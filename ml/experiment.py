"""Forward synthetic reliability experiment. No production pilot mutations."""
import argparse
import hashlib
import json
import math
import random
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
FEATURES=["age_operating_hours","workload","vibration","temperature","current_index",
          "vibration_mean_8","temperature_mean_8","current_mean_8"]
SENSOR_FEATURES=FEATURES[1:]

def load():
    config=(ROOT/"config/reliability_experiment.json").read_bytes()
    master=(ROOT/"config/master_data.json").read_bytes()
    return json.loads(config),json.loads(master),hashlib.sha256(config+b"\0"+master).hexdigest()

def simulate(c,m,digest):
    """Emit pre-outcome sensor values, then sample a failure in the following slot."""
    begin,end=map(date.fromisoformat,(c["start_date"],c["end_date"]))
    tz=ZoneInfo(c["timezone"])
    step=c["sample_minutes"]
    assets={r["id"]:r for r in m["resources"]}
    slots=[]
    for n in range((end-begin).days+1):
        day=begin+timedelta(days=n)
        if day.weekday()>=5: continue
        for shift,base in (("A",360),("B",840)):
            for minute in range(base,base+480,step):
                if base+240<=minute<base+270: continue
                local=datetime.combine(day,time(),tzinfo=tz)+timedelta(minutes=minute)
                slots.append((local.astimezone(timezone.utc),day.isoformat(),shift))
    telemetry=[]; states=[]; outcomes=[]
    for scenario in c["scenarios"]:
        for asset in c["instrumented_resources"]:
            r=assets[asset]
            # Stable independent streams for each resource; no Python hash randomization.
            seed=int.from_bytes(hashlib.sha256(f'{c["seed"]}:{scenario["id"]}:{asset}'.encode()).digest()[:8],"big")
            rng=random.Random(seed)
            run=f'rel-{digest[:12]}-{scenario["id"]}'
            key=dict(run_id=run,scenario_id=scenario["id"],resource_id=asset,source_type="synthetic")
            episode=1; age=0; op_index=0; damage=c["initial_damage"]
            down=0; pending=None; service_slots=0
            pm_at=r["maintenance_interval_operating_hours"]*60//step
            for stamp,local_day,shift in slots:
                end_stamp=stamp+timedelta(minutes=step)
                ep=f'{asset}-{episode:05d}'
                status="IDLE"
                if down:
                    status="CORRECTIVE" if pending=="failure" else "PREVENTIVE"
                    down-=1
                    if not down:
                        # Repair completion is a prospective reset, not used as a feature before it occurs.
                        episode+=1; age=0; damage=c["initial_damage"]; pending=None
                elif rng.random()>=c["idle_probability"]:
                    status="RUN"; op_index+=1
                    workload=rng.uniform(0.65,1.25)
                    # Abstract condition channels; not calibrated physical units.
                    vib=1.0+1.4*damage+0.18*workload+rng.gauss(0,0.14)
                    temp=35+12*damage+5*workload+rng.gauss(0,1.3)
                    current=0.8+0.35*workload+0.24*damage+rng.gauss(0,0.06)
                    telemetry.append(dict(key,episode_id=ep,operating_index=op_index,
                        sample_utc=stamp,local_date=local_day,shift_id=shift,
                        age_operating_hours=age*step/60,workload=workload,
                        vibration=vib,temperature=temp,current_index=current))
                    # Independent random draw conditional only on current state.
                    if scenario["mode"]=="memoryless":
                        hazard=1-math.exp(-step/(60*r["modeled_failure_interval_hours"]))
                    else:
                        hazard=scenario["hazard_multiplier"]*(0.00015+0.025/(1+math.exp(-8*(damage-1.05))))
                    age+=1
                    damage+=max(0,rng.gauss(0.0047*workload,0.0017))
                    kind=None
                    if rng.random()<hazard:
                        kind="failure"; service_slots=math.ceil(r["modeled_repair_minutes"]/step)
                    elif age>=pm_at:
                        kind="preventive"; service_slots=c["preventive_service_slots"]
                    if kind:
                        outcomes.append(dict(key,episode_id=ep,outcome=kind,event_utc=end_stamp,
                            last_operating_index=op_index))
                        pending=kind; down=service_slots
                states.append(dict(key,episode_id=ep,slot_start_utc=stamp,slot_end_utc=end_stamp,
                    local_date=local_day,shift_id=shift,state=status))
    return pd.DataFrame(telemetry),pd.DataFrame(states),pd.DataFrame(outcomes)

def features_and_labels(t,e,c):
    keys=["scenario_id","resource_id","episode_id"]
    t=t.sort_values(keys+["operating_index"]).reset_index(drop=True).copy()
    g=t.groupby(keys,sort=False)
    for col in ["vibration","temperature","current_index"]:
        output="current_mean_8" if col=="current_index" else col+"_mean_8"
        t[output]=g[col].transform(lambda x:x.rolling(8,min_periods=1).mean())
    endpoint=g["operating_index"].transform("max")
    ends=e[keys+["outcome","last_operating_index"]]
    t=t.merge(ends,on=keys,how="left",validate="many_to_one")
    # A sample occurs at slot start; a failure at that slot's end is one slot ahead.
    horizon=c["horizon_operating_hours"]*60//c["sample_minutes"]
    remaining=endpoint.to_numpy()-t.operating_index.to_numpy()+1
    failure=t.outcome.eq("failure").to_numpy()
    labels=np.where(failure & (remaining<=horizon),1,np.where(remaining>=horizon,0,-1))
    t["label"]=labels
    t["lead_operating_hours"]=np.where(labels==1,remaining*c["sample_minutes"]/60,np.nan)
    t["split"]="excluded"
    # Whole maintenance episodes assigned to one chronological block; a seven-day
    # calendar embargo on both sides also avoids boundary look-ahead.
    first=g["sample_utc"].transform("min").to_numpy()
    last=g["sample_utc"].transform("max").to_numpy()
    val=pd.Timestamp(c["split_dates"]["validation_start"],tz=c["timezone"]).tz_convert("UTC")
    test=pd.Timestamp(c["split_dates"]["test_start"],tz=c["timezone"]).tz_convert("UTC")
    gap=pd.Timedelta(days=c["purge_calendar_days"])
    first=pd.to_datetime(first,utc=True); last=pd.to_datetime(last,utc=True)
    t.loc[last<val-gap,"split"]="train"
    t.loc[(first>=val+gap)&(last<test-gap),"split"]="validation"
    t.loc[first>=test+gap,"split"]="test"
    # Model inputs explicitly exclude outcome, episode identifiers and lead time.
    return t

def verify(t,s,e,f,c):
    keys=["scenario_id","resource_id","episode_id"]
    horizon=c["horizon_operating_hours"]*60//c["sample_minutes"]
    checks={}
    def gate(name,ok): checks[name]=bool(ok)
    gate("unique_sensor_timestamp",not t.duplicated(["scenario_id","resource_id","sample_utc"]).any())
    gate("unique_resource_slot",not s.duplicated(["scenario_id","resource_id","slot_start_utc"]).any())
    gate("one_episode_outcome",not e.duplicated(keys).any())
    gate("only_synthetic",all(x.source_type.eq("synthetic").all() for x in (t,s,e)))
    merged=t.merge(s[["scenario_id","resource_id","slot_start_utc","state"]],left_on=["scenario_id","resource_id","sample_utc"],right_on=["scenario_id","resource_id","slot_start_utc"],how="left",validate="one_to_one")
    gate("telemetry_only_running",merged.state.eq("RUN").all() and len(t)==s.state.eq("RUN").sum())
    gate("finite_features",np.isfinite(f[FEATURES].to_numpy()).all())
    gate("one_split_per_episode",f.groupby(keys).split.nunique().max()==1)
    gate("positive_label_lead",f.loc[f.label.eq(1),"lead_operating_hours"].between(c["sample_minutes"]/60,c["horizon_operating_hours"]).all())
    # Independently recompute labels using the recorded outcome and episode end.
    ends=t.groupby(keys).operating_index.max().rename("last_observed").reset_index()
    a=f.merge(ends,on=keys,validate="many_to_one")
    distance=a.last_observed-a.operating_index+1
    expected=np.where(a.outcome.eq("failure")&(distance<=horizon),1,np.where(distance>=horizon,0,-1))
    gate("label_reconciliation",np.array_equal(a.label.to_numpy(),expected))
    gate("outcome_after_observation",(e.merge(t[keys+["operating_index","sample_utc"]],left_on=keys+["last_operating_index"],right_on=keys+["operating_index"],validate="one_to_one").eval("event_utc > sample_utc")).all())
    gate("feature_allowlist",not set(FEATURES)&{"outcome","label","lead_operating_hours","episode_id","last_operating_index"})
    eligible=f[f.label.ge(0)&f.split.ne("excluded")]
    groups=eligible.groupby(["scenario_id","split"])
    gate("all_nine_splits_present",len(groups)==9)
    gate("both_classes_each_split",groups.label.nunique().eq(2).all())
    positives=eligible[eligible.label.eq(1)].groupby(["scenario_id","split"]).episode_id.nunique()
    gate("minimum_five_failure_episodes_per_split",len(positives)==9 and positives.ge(5).all())
    return checks

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--out",type=Path,default=ROOT/"build/reliability")
    args=ap.parse_args()
    out=args.out; out.mkdir(parents=True,exist_ok=True)
    c,m,digest=load()
    t,s,e=simulate(c,m,digest)
    f=features_and_labels(t,e,c)
    checks=verify(t,s,e,f,c)
    # Repeat forward generation to verify deterministic records, not compressed bytes.
    t2,s2,e2=simulate(c,m,digest)
    checks["deterministic_replay"]=t.equals(t2) and s.equals(s2) and e.equals(e2)
    for name,frame in (("telemetry",t),("resource_slots",s),("maintenance_outcomes",e),("model_dataset",f)):
        frame.to_parquet(out/f"{name}.parquet",index=False,compression="zstd")
    report={"passed":all(checks.values()),"checks":checks,"config_hash":digest,"source_type":"synthetic",
        "counts":{"telemetry_samples":len(t),"resource_slots":len(s),"maintenance_outcomes":len(e)},
        "outcomes":e.groupby(["scenario_id","outcome"]).size().unstack(fill_value=0).reset_index().to_dict("records"),
        "split_counts":f.groupby(["scenario_id","split","label"]).size().rename("rows").reset_index().to_dict("records")}
    (out/"data_validation.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
    if not report["passed"]: raise SystemExit(1)

if __name__=="__main__": main()
