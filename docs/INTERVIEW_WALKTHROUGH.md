# FactoryIQ — interview walkthrough and practice plan

## Lead with the problem (30 seconds)
FactoryIQ is an AI-assisted portfolio project for a fictional turbocharger manufacturing division. The business question is how production capacity, equipment reliability, quality and inventory decisions affect customer service and manufacturing costs. It uses a reproducible synthetic manufacturing model because it does not have proprietary factory data. Ghost Warehouse is a planned downstream customer, not an existing integration.

## Demonstrate the pipeline (60–90 seconds)
1. Start at config/factory_design.json and config/master_data.json. Explain SKUs, bills of materials, routing, resources, shifts and prices as assumptions.
2. Open scripts/pilot.py. Explain how the minute-level simulation moves serials through finite resources, consumes material lots, records rework and produces shipments. Explain why independently random tables would not reconcile.
3. Open sql/001_schema.sql and scripts/validate_pilot.py. Pick the unit/work_order foreign key, then explain why cross-row inventory conservation and no-overlap checks need more than foreign keys.
4. Open analytics/kpis.sql and finance/build.py. Explain that OEE is based on planned and productive time; shipment fill rate and delivery OTIF are different. Trace unit costs from WIP to COGS on dispatch; remaining payroll and unallocated overhead are period expenses, not double counted.
5. Open warehouse/models and warehouse/verify.py. Explain bronze/silver/gold and dbt source/ref lineage. The verified pilot warehouse had 45 models, 150 dbt tests, 44 additional checks, and 12 matching reference reports.
6. Open ml/experiment.py, ml/train.py and docs/INTERVIEW_ML.md. Explain what a feature and label mean, why training/validation/test are chronological, and how the baseline controls complexity. Keep the telemetry experiment separate from December production.

## Three evidence-based findings to practice
- December pilot: 1,813 released of 1,840 starts; 20 scrap and 7 ending WIP. Dispatch fill rate 97.87%, delivery OTIF 85.83%. Explain how these denominators differ.
- Modeled plant operating surplus $103,958.75 on $814,600 revenue, not real-world income or full-company net profit. Trace one shipped serial and cost allocation.
- Predictive maintenance: age-only model detected 43/47 eligible failures, 88 false alerts, 4.75 operating-hour median lead time. Sensor models did not consistently improve policy loss. ROC-AUC is discrimination, not accuracy. No real-world model validation or deployment.

## Annual service case study (90 seconds)
The separate full-year baseline shipped 98.01% of ordered units, yet only 26.61% of matured order lines arrived on time and in full. The question was whether changing planning targets and replenishment on existing modeled equipment could improve customer service. In the validated experiment, 84/day raised OTIF to 79.39% and 88/day to 99.87%; ending inventory increased from $112,604.50 in the control to $372,027.22 and $624,157.98 respectively. No actual factory, revenue or investment result. Explain that the plan also changes stock policy, one realization is insufficient, and total inventory represents capital tied up rather than a direct P&L expense. Before presenting, personally recreate the comparison using the underlying CSV or a grouped SQL query and explain why the highest service target need not be the best policy.

## Demand planning case (validated)
Describe the objective as forecasting ordered demand, not sales or shipped units, at SKU/week grain. Explain chronological validation and test, simple benchmarks, WAPE versus bias, and how an availability buffer affects modeled unmet and excess units. Validated test WAPE 5.41% for the validation-selected fixed plan reference (282 absolute error units over 5,214 ordered); the known plan shapes the synthetic demand generator so do not generalize this ranking. q80/q90 validation-calibrated availability targets reduced modeled shortfalls from 148 to 63/37 and increased excess target units from 134 to 335/426. Coverage proxy is not actual OTIF or inventory optimization. See docs/DEMAND_FORECAST.md for evidence and hands-on SQL and calculation exercises.

## Constrained inventory decision (validated)
Translate a forecast into a plan by subtracting opening finished stock, adding prior backlog and a calibrated buffer, then dividing by estimated completion yield. Allocate subject to modeled starts, station standard-minute budgets and stock space. Explain why this is a simplified weekly replay, why it is not order-level OTIF or a globally optimal schedule, and why assumed holding/backlog exposure cannot be presented as profit. In the 13-week synthetic weekly replay, adaptive q90 ended at 3 backorders and 36 FG versus fixed 88 at 55 and 78, with 8 more starts in total. Same-week unit dispatch was only 64.94% versus 63.06%, so do not conflate closure with timely service. The simplified score is lowest for no buffer at a $2 backlog penalty and q90 at higher specified penalties. See docs/INVENTORY_STUDY.md for a SQL exercise and evidence.

## Interactive demo
Open the generated FactoryIQ dashboard. Begin with annual overview and the fill vs OTIF discrepancy; use customer, SKU and due-month filters to explain order-line versus unit grain. Switch operations month/station filters and explain weighted OEE. Show the separate planning study choices, cost sensitivity and reliability negative control. Use the Data & methodology view to trace a metric to the validated source. Download one view and recreate an aggregation in SQL before claiming proficiency. See docs/DASHBOARD.md.

## Role-specific emphasis
Data analyst: business metrics, denominator choice, cost/revenue and recommendation. Data engineer: ingestion, schema/grain, foreign keys, Parquet, dbt lineage, repeatable CI, parity checks. Data scientist: assumptions, target definition, leakage, baselines, model comparison, negative control and uncertainty. For any role, explain the actual work you understand, not every tool in the README.

## Practice before claiming proficiency
Reproduce the December run and query a table yourself. Write a grouped SQL query for daily output, then trace one serial through unit, production_event, material_movement and shipment_serial. Explain a failed validation and its correction (e.g. isolated read-only comparison of DuckDB views). Change one simulation assumption, predict its effect before running, compare outputs, and document the result. Re-run the predictive experiment, identify the feature allowlist and label logic, explain what a false alert means, and calculate one simple metric by hand. Practice a two-minute walkthrough aloud without reading. State AI assistance transparently: you directed project design and reviewed the generated implementation; distinguish work you personally ran or modified from work executed by the assistant. Do not claim production experience or independent implementation until you have demonstrated it.

## Links
README.md, docs/PILOT.md, docs/ANALYTICS.md, docs/FINANCE.md, docs/WAREHOUSE.md, docs/RELIABILITY_EXPERIMENT.md and docs/INTERVIEW_ML.md. December and annual results above are separately labeled; do not add them together.
