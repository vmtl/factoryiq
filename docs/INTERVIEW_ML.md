# Interview practice — FactoryIQ predictive maintenance

## Explain it in 30 seconds (adapt after reviewing and running the code yourself)
FactoryIQ is a synthetic automotive manufacturing project. Its predictive maintenance experiment tests whether operating-age and condition measurements can estimate a machine's risk of corrective failure within the next eight operating hours. The simulator generates readings before sampling failures; the model learns from labeled historical examples, and is evaluated on later, unseen time periods. A simpler maintenance-age logistic regression had almost the same discrimination as the sensor-based models and the lowest modeled alert loss in the primary scenario. The experiment shows the research workflow, not proven performance on real machinery.

## Understand the pieces
Feature = input available at prediction time: operating hours since maintenance, workload, vibration, temperature, current index and recent rolling averages. Label = whether a corrective failure occurs within the next 32 operating samples; incomplete follow-up is excluded unless failure is observed. Logistic regression maps a weighted combination of inputs into a probability; random forest combines decision trees to capture nonlinear relationships. Fit only on training data. Select alert threshold on validation data. Test on held-out later episodes. Censor preventive service/end-of-study where follow-up is incomplete. Group entire episodes and embargo boundaries to avoid leakage.

ROC-AUC measures ranking discrimination, not accuracy or the fraction of failures predicted. Average precision summarizes precision-recall performance; a prevalence baseline is important when positives are rare. Episode recall counts distinct failures warned about, not individual positive rows. The simulated policy costs one unit per false alert and ten per missed eligible failure; these are not dollars or measured savings.

## Evidence to remember
- Primary condition scenario: age-only ROC-AUC 0.8779, condition logistic 0.8782, random forest 0.8727; age-only policy loss 128 vs 136/137.
- Age-only detected 43/47 eligible held-out failure episodes, 88 false alerts, median 4.75 operating hours lead.
- Memoryless negative control had near-chance discrimination, consistent with no strong predictive signal.
- 171,155 observations across three separate scenarios, not actual factory sensor readings. No deployed model, no real-world validation; uncertainty across seeds and new machines remains future research.

## Common interview questions
Why not use random split? Adjacent observations and failure episodes are correlated. Random splitting could leak information into the test set. Why compare age-only? A complex sensor model must earn its added cost. Why synthetic data? Publicly available plant-specific failure histories were not used; simulation lets us exercise the workflow under explicit assumptions without pretending to measure actual machines. How would you productionize it? Obtain real sensor and maintenance records, validate timestamps and labels, test on independent machines/time periods, calibrate risk and alert costs, monitor drift, integrate with maintenance workflow, and evaluate prospective impact.

## Ownership and practice
The implementation was developed with AI-assisted tooling. Do not claim to have personally hand-written or independently validated every line. Before listing advanced skills as personal proficiency, run the experiment, inspect the code, explain the feature/label pipeline, change a parameter, reproduce metrics, and be able to discuss tradeoffs. Use this guide as a practice aid, not a memorized claim. Source: docs/RELIABILITY_EXPERIMENT.md and successful run 49601609161.
