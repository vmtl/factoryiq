# Predictive maintenance experiment v0.6 — executed research baseline

Separate prospective synthetic experiment, not the December production history. Four existing resource IDs (FIN-01, FIN-02, BAL-01, TST-01), 15-minute slots during modeled weekday shifts excluding breaks, calendar 2025. Each resource operates independently; no production order coupling, shared technician constraints, or real sensor data. Service consumes scheduled slots and may span nights/weekends. Idle slots have no telemetry. Fixed seed streams are keyed by scenario and resource.

Three scenarios: condition-dependent hazard, lower hazard sensitivity, memoryless negative control. Vibration, temperature and current index are invented abstract readings of current latent damage and workload with independent noise. Failure is sampled prospectively at the end of the current interval. Corrective service or preventive maintenance resets degradation only after service finishes. No future failure timestamps are used in feature construction. No engineering calibration or claim of actual predictive performance.

Label is corrective failure within the next 32 operating samples (eight operating hours); failure at the end of current interval is one sample ahead. Preventive maintenance or end of study before sufficient follow-up censors negatives. Features use current measurements, elapsed operating hours since maintenance, and rolling means of the last eight samples within the episode. The model input allowlist excludes outcome, future timestamps, episode identifiers and lead time. Whole episodes belong to a single chronological split or are excluded; seven-day embargo at both split boundaries. Training only fits preprocessing and models; validation only selects alert thresholds; held-out test never used for tuning.

Four comparisons per scenario: prevalence baseline, age-only logistic regression, condition-aware logistic regression, random forest. Average precision (stepwise PR summary, not trapezoidal PR-AUC), ROC AUC, Brier score, observation-level precision/recall. Alert policy uses eight operating hours of cooldown per asset, one cost unit per false alert and ten per missed eligible failure episode, not dollars. Report episode recall, lead time and false alerts per eight eligible operating hours; censored/excluded rows omitted from policy evaluation, so not a deployed continuous alert rate. Test scores are evidence of performance inside the modeled process only. No guaranteed advantage over the age baseline or control.

Run pip install -r ml/requirements.txt, python ml/experiment.py, python ml/train.py. CI gates data quality, deterministic replay, minimum episode counts, class coverage, model probability bounds and threshold reuse. Output Parquet telemetry/state/outcomes/features/held-out predictions and JSON validation/evaluation reports. No deployed model, no integration with Ghost Warehouse. No live database or changes to baseline.


## Executed evidence — 2026-12-15
[Successful workflow 49601609161](https://github.com/vmtl/factoryiq/actions/runs/49601609161), commit ee6ea61498a7eaba69d4ffefd0f25991741c7330, artifact 16908149335. All 15 data and 25 evaluation checks passed. 171,155 telemetry observations across 187,920 scheduled resource slots and 693 maintenance triggers (504 corrective failures, 189 preventive). Three separate synthetic histories, not 504 actual failures at a single factory.

| Scenario | Model | Test average precision | Test ROC-AUC | Alert-policy loss (units) |
|---|---|---:|---:|---:|
| Degradation | Prevalence | 0.1200 | 0.5000 | 348 |
| Degradation | Age only | 0.4829 | 0.8779 | 128 |
| Degradation | Condition logistic | 0.4847 | 0.8782 | 136 |
| Degradation | Condition forest | 0.4947 | 0.8727 | 137 |
| Lower hazard | Prevalence | 0.1095 | 0.5000 | 358 |
| Lower hazard | Age only | 0.4160 | 0.8559 | 175 |
| Lower hazard | Condition logistic | 0.4130 | 0.8564 | 189 |
| Lower hazard | Condition forest | 0.4100 | 0.8394 | 175 |
| Memoryless control | Prevalence | 0.0603 | 0.5000 | 250 |
| Memoryless control | Age only | 0.0643 | 0.4550 | 250 |
| Memoryless control | Condition logistic | 0.0661 | 0.5287 | 250 |
| Memoryless control | Condition forest | 0.0660 | 0.4817 | 240 |

The age-only model had the lowest held-out policy loss in the primary scenario (43/47 eligible episodes detected, 88 false alerts, median first true alert lead 4.75 operating hours). Sensor-aware models did not consistently improve upon age-only across scenarios. The memoryless control produced near-chance discrimination. This is a descriptive comparison on one seeded realization per scenario, not a statistically established superiority claim or deployable model selection based on test results. A future deployment decision would require independent new data, uncertainty analysis, an operational alert-policy evaluation including censored periods, realistic degradation variability and actual sensor validation. No trained model binary was published; reproducible training code, held-out scores, and data are in the workflow artifact. No live machine integration or Ghost Warehouse modification.
