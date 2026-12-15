# Predictive maintenance research design — proposed v0.6

This phase follows validated management accounting. Preserve the December baseline unchanged. Its existing failure clock is exponential in operating time, independent of sensor readings; adding sensor values after observing breakdowns would not justify predictive performance. Use a separate prospective synthetic reliability experiment with its own seed, run ID and versioned configuration.

## Simulation design
- Scope initial instrumentation to the balancing, precision finishing and functional testing cells. Keep station and resource identifiers from the existing master.
- Simulate latent degradation forward in time as a function of operating minutes, resource-specific random increments and workload; maintenance modifies degradation at completion. Generate vibration, temperature and other abstract condition channels from the current latent state plus independent noise. Generate failure risk from the same current state; do not use realized future failure time to construct sensor readings.
- Treat signal scales, degradation parameters and hazard relationships as invented research inputs, not physical measurements or calibration. Bench resources without physical sensors should remain uninstrumented.
- Timestamp events in UTC, keep facility-local calendar labels, and distinguish RUN/IDLE/DOWN/maintenance. Record downtime, repair completion and censoring; no sensor values during intervals where sampling is not modeled. Separate latent simulation state (audit only) from model inputs.
- Establish a longer chronological simulation with enough independent failure episodes; do not fabricate positive counts or assume the one-month baseline is adequate. Retain a memoryless failure scenario as a negative control.

## Prediction task
At each eligible operating-time observation, estimate probability of corrective failure in the next eight operating hours. Exclude observations without sufficient future follow-up unless a failure occurs before censoring; define preventive intervention censoring before fitting. Feature windows must end at or before prediction time. Do not include future failure, future maintenance, repair durations, latent truth, episode length, remaining life or outcome-derived fields.

Use chronological train/validation/test blocks with a purge gap covering the label horizon; group adjacent samples by failure episode and report episode counts and class prevalence. Fit preprocessing on training only. Compare simple elapsed operating time since maintenance and prevalence baselines to regularized logistic regression and a tree model. Tune alert threshold only on validation; report PR-AUC, ROC-AUC where defined, precision/recall, false alarms per operating day and lead-time distribution for detected episodes. Test performance must remain unknown until execution. Reject unsupported generalization to real machines.

## Deliverables and gates
Versioned simulator and telemetry Parquet, schema and data quality checks, reproducible training/evaluation pipeline, documented feature/label lineage, held-out results and a cost-sensitive alert policy experiment. Show sensitivity to different degradation assumptions and negative-control performance. No changes to Ghost Warehouse, no live database or deployment required. Integrate validated summaries into FactoryIQ only after gates pass.
