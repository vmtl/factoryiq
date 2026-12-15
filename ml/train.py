"""Chronological held-out evaluation; validation-only alert threshold selection."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score, brier_score_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from experiment import FEATURES, ROOT, load

def policy(frame, scores, threshold, horizon_steps, false_cost, missed_cost):
    a=frame[["resource_id","episode_id","operating_index","label","lead_operating_hours"]].copy()
    a["score"]=scores
    a=a.sort_values(["resource_id","operating_index"])
    positive_episodes=set(zip(a.loc[a.label.eq(1),"resource_id"],a.loc[a.label.eq(1),"episode_id"]))
    detected=set(); lead=[]; alerts=0; false=0; last={}
    for r in a.itertuples(index=False):
        if r.score<threshold or r.operating_index-last.get(r.resource_id,-10**12)<horizon_steps: continue
        last[r.resource_id]=r.operating_index; alerts+=1
        if r.label==1:
            key=(r.resource_id,r.episode_id)
            if key not in detected: lead.append(float(r.lead_operating_hours))
            detected.add(key)
        else: false+=1
    missed=len(positive_episodes-detected)
    return {"threshold":float(threshold),"alerts":alerts,"false_alerts":false,"detected_episodes":len(detected),
      "eligible_failure_episodes":len(positive_episodes),"missed_episodes":missed,
      "episode_recall":len(detected)/len(positive_episodes) if positive_episodes else None,
      "false_alerts_per_8_eligible_operating_hours":false/(len(a)/horizon_steps) if len(a) else None,
      "median_lead_operating_hours":float(np.median(lead)) if lead else None,
      "lead_operating_hours":lead,"policy_loss_units":false_cost*false+missed_cost*missed}

def choose_threshold(frame, scores, c):
    h=c["horizon_operating_hours"]*60//c["sample_minutes"]
    cost=c["alert_cost"]
    thresholds=np.unique(np.r_[np.linspace(0,1,21),np.quantile(scores,[.25,.5,.75,.9,.95,.99]),1.01])
    values=[policy(frame,scores,x,h,cost["false_alert"],cost["missed_failure_episode"]) for x in thresholds]
    return min(values,key=lambda x:(x["policy_loss_units"],x["false_alerts"],-x["threshold"]))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--out",type=Path,default=ROOT/"build/reliability")
    args=ap.parse_args(); out=args.out
    c,_,digest=load()
    data_report=json.loads((out/"data_validation.json").read_text())
    if not data_report["passed"] or data_report["config_hash"]!=digest: raise ValueError("Data gate failed")
    df=pd.read_parquet(out/"model_dataset.parquet")
    df=df[df.label.ge(0)&df.split.ne("excluded")].copy()
    results=[]; predictions=[]; checks={}
    horizon=c["horizon_operating_hours"]*60//c["sample_minutes"]
    cost=c["alert_cost"]
    for scenario,part in df.groupby("scenario_id"):
        train,val,test=(part[part.split.eq(s)].copy() for s in ("train","validation","test"))
        assert train.sample_utc.max()<val.sample_utc.min()<test.sample_utc.min()
        models={
          "prevalence":(None,[]),
          "age_only":(make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000,random_state=42)),["age_operating_hours"]),
          "condition_logistic":(make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000,random_state=42)),FEATURES),
          "condition_forest":(RandomForestClassifier(n_estimators=100,min_samples_leaf=30,max_depth=9,n_jobs=2,random_state=42),FEATURES)}
        for name,(model,cols) in models.items():
            if model is None:
                v=np.full(len(val),train.label.mean()); p=np.full(len(test),train.label.mean())
            else:
                model.fit(train[cols],train.label)
                v=model.predict_proba(val[cols])[:,1]
                p=model.predict_proba(test[cols])[:,1]
            selected=choose_threshold(val,v,c)
            threshold=selected["threshold"]
            decision=p>=threshold
            tp=int(np.sum(decision & test.label.eq(1).to_numpy()))
            fp=int(np.sum(decision & test.label.eq(0).to_numpy()))
            fn=int(np.sum(~decision & test.label.eq(1).to_numpy()))
            held=policy(test,p,threshold,horizon,cost["false_alert"],cost["missed_failure_episode"])
            result={"scenario_id":scenario,"model":name,"features":cols,
                "train_rows":len(train),"validation_rows":len(val),"test_rows":len(test),
                "test_prevalence":float(test.label.mean()),"test_average_precision":float(average_precision_score(test.label,p)),
                "test_roc_auc":float(roc_auc_score(test.label,p)),"test_brier":float(brier_score_loss(test.label,p)),
                "test_precision":tp/(tp+fp) if tp+fp else None,"test_recall":tp/(tp+fn) if tp+fn else None,
                "validation_policy":selected,"test_policy":held}
            results.append(result)
            z=test[["run_id","scenario_id","resource_id","episode_id","sample_utc","label"]].copy()
            z["model"]=name; z["probability"]=p; z["threshold"]=threshold
            predictions.append(z)
            checks[f"{scenario}_{name}_probabilities"]=bool(np.isfinite(p).all() and ((p>=0)&(p<=1)).all())
            checks[f"{scenario}_{name}_threshold_reused"]=held["threshold"]==selected["threshold"]
    checks["all_model_scenario_pairs"]=len(results)==12
    result={"passed":all(checks.values()),"source_type":"synthetic","config_hash":digest,
        "checks":checks,"results":results,"warning":"Synthetic signal generation defines the learnable relationship. Held-out scores do not establish real equipment validity."}
    pd.concat(predictions,ignore_index=True).to_parquet(out/"heldout_predictions.parquet",index=False,compression="zstd")
    (out/"model_evaluation.json").write_text(json.dumps(result,indent=2)+"\n")
    compact=[{k:r[k] for k in ("scenario_id","model","test_rows","test_prevalence","test_average_precision","test_roc_auc","test_brier","test_precision","test_recall")} | {"test_policy":{k:v for k,v in r["test_policy"].items() if k!="lead_operating_hours"}} for r in results]
    print(json.dumps({"passed":result["passed"],"checks":checks,"results":compact},indent=2))
    if not result["passed"]: raise SystemExit(1)

if __name__=="__main__": main()
