# Weekly demand forecasting and planning — validated evaluation
## Stakeholder assignment
A production planner needs a defensible one-week demand estimate by SKU and a way to discuss buffer availability with inventory and operations managers. Demand is ordered units on the customer order date in plant-local time, not units shipped (which are capacity constrained) or due-date cohorts. Six SKUs and a calendar spine retain no-order periods as genuine zeros. Reconcile all 2025 demand to the validated annual warehouse; exclude the incomplete first and last Monday–Sunday weeks from modeling, not from the source reconciliation.

## Methods and acceptance criteria
51 complete weeks: first 26 initial training, next 12 validation, final 13 test. As of the Monday forecast origin use only data through the previous Sunday. Compare last week, 4-week mean, expanding mean, exponential smoothing (fixed alpha 0.3), and nominal five-workday production plan reference (known prior assumption, strongly related to the synthetic generator). No seasonality is assumed. Select one method globally by pooled SKU-week validation WAPE, using predeclared method order to resolve ties. On test, roll forward one week at a time as actuals become known, preserving the chosen method and alpha; evaluate all methods transparently, but do not switch selected method using test outcomes. MAE measures average absolute error in units, WAPE = sum absolute error / sum actual units, and bias = signed forecast-minus-actual / sum actual units. Pooled WAPE is weighted by demand units; SKU-level results are also exported. A zero actual denominator produces undefined WAPE, not zero. No random split, future covariates, or training on shipped units. No empirical sales or genuine seasonal inference.

## From forecasts to a planning decision
Calibrate nonnegative residual buffers by SKU on 12 validation weeks only, using nearest-rank 80th and 90th quantiles of actual minus forecast. Compare unbuffered, q80 and q90 on the 13 held-out weeks. Round availability targets up to whole units; count covered SKU-weeks, unmatched units below target and excess target units. Larger buffers can reduce shortages while increasing excess. This is an unconstrained **availability target sensitivity**, not a realized inventory policy: no carryover, physical capacity, supplier lead time, scrap, holding cost, sales lost, or fulfillment timing. Do not interpret coverage as order OTIF or assign forecast-based production starts directly. For real procurement, forecast horizons must match lead times (some modeled suppliers require up to 15 days); evaluate multiweek cumulative errors before procurement use. Forecast errors and buffer performance are from one synthetic history and small calibration samples; coverage targets are not guaranteed. Use the result to justify whether further policy simulation is worthwhile.

## Reproduce
Download the validated annual warehouse artifact from run 49632249877 into build/warehouse-source. Install requirements, execute unit tests and run:
```sh
python -m unittest discover -s forecast -p 'test_*.py' -v
python forecast/run.py --source build/warehouse-source --out build/forecast
```
Artifacts: weekly demand (including partial weeks), per-method as-of backtest, SKU and pooled metrics, calibration, held-out availability targets and summary, machine-readable provenance and validation report. Do not treat future demand as actual data or deploy through Ghost Warehouse. No changes to baseline data.

## Interview exercise
1. Write the GROUP BY query for weekly ordered quantity; explain why shipment data can understate demand.
2. By hand, forecast a next week using four previous observations and compute absolute error. Describe what exponential smoothing does and why simple baselines matter.
3. Explain why the chronological split matters, why rolling one-step forecasts may use earlier test actuals only after they occur, and how validation selection avoids test tuning.
4. Show validation and test errors side by side; explain if a more complex method loses. Recommend a buffer based on the shortage/excess tradeoff, not imagined realized service or profit.
5. Explain what is AI-assisted and what you personally ran, queried, modified, or verified. This is a portfolio study, not a claimed production forecasting system.

## Executed evidence — December 15, 2026
[Successful workflow 49634163554](https://github.com/vmtl/factoryiq/actions/runs/49634163554), commit ca36d6e421f1ecbd00b2494ddabccc8e3f902f86, artifact 16924531593 (expires January 14, 2027). Six unit tests and 19 study validation checks passed; annual warehouse remained unchanged. Reconciled 1,566 order lines and 20,995 units; 20,512 across 51 complete weeks and 483 across two partial weeks, explicitly excluded from modeling. Validation 72 SKU-weeks; test 78 SKU-weeks, 5,214 units. Training week starts 2025-01-06 through 2025-06-30, validation 2025-07-07 through 2025-09-22, test 2025-09-29 through 2025-12-22.

| Method | Validation WAPE | Test WAPE | Test MAE (units per SKU-week) | Test bias |
|---|---:|---:|---:|---:|
| Fixed plan reference | 6.02% | 5.41% | 3.62 | -0.27% |
| Expanding average | 6.31% | 5.56% | 3.71 | 0.35% |
| 4-week moving average | 6.52% | 5.82% | 3.89 | 0.21% |
| Last week | 8.66% | 7.42% | 4.96 | 0.29% |
| Exponential smoothing | 6.61% | 5.75% | 3.84 | 0.07% |

The validation-selected method, fixed plan reference, also had the lowest held-out WAPE. It forecasts 5,200 units in aggregate against 5,214 ordered. Total absolute SKU-week error = 282 units; signed forecast error = -14. WAPE 282/5,214 = 5.4085%, not "94.59% accuracy." This outcome is unsurprising because the synthetic demand generator draws demand around the known plan; it does not establish a general superiority of fixed plans over forecasting. No independent demand trends were represented. The expanding mean is the best history-only method in this holdout, but there is no statistical evidence of a meaningful difference.

| Target policy | Target units | Fully covered SKU-weeks | Shortfall units | Excess target units | Unit demand proxy coverage |
|---|---:|---:|---:|---:|---:|
| unbuffered | 5200 | 42/78 (53.85%) | 148 | 134 | 97.16% |
| residual_q80 | 5486 | 61/78 (78.21%) | 63 | 335 | 98.79% |
| residual_q90 | 5603 | 66/78 (84.62%) | 37 | 426 | 99.29% |

The q80 scenario reduces potential shortfall from 148 to 63 units and increases excess target from 134 to 335 units. q90 further reduces shortfall by 26 units but increases excess by 91 compared with q80. Neither is a recommendation to produce that quantity, nor a proven optimal policy. Evaluate stock carryover, yield, constrained production, customer delivery time and holding/shortage economics before recommending an actual policy. A 90th-percentile validation residual did not guarantee 90% held-out SKU-week coverage.

## Interview walkthrough with numbers
- Business: "In an AI-assisted synthetic case study I evaluated weekly SKU demand estimates to support production planning. I used booked orders rather than shipments because shipments are constrained by availability."
- Method: 26 initial training weeks, 12 validation, 13 test; compare basic references, choose on validation, roll forecasts using only completed weeks. Explain fixed plan advantage under the simulator.
- Result: 5.41% held-out WAPE, 282 total absolute error units over 5,214 demand units; net underforecast 14 units does not cancel absolute errors.
- Recommendation: retain the fixed reference for this model; examine calibrated buffers, then test the policy with physical constraints and costs. Do not claim realized improvement. Explain what changed in the project and what you personally analyzed or executed rather than claiming independent authorship.

Hands-on exercise using the forecast artifact:
```sql
-- DuckDB, from the extracted artifact directory.
SELECT method,
       SUM(ABS(forecast_units - actual_units)) AS absolute_error_units,
       SUM(forecast_units - actual_units) AS signed_error_units,
       100.0 * SUM(ABS(forecast_units - actual_units))
             / NULLIF(SUM(actual_units), 0) AS wape_pct
FROM read_csv_auto('backtest.csv')
WHERE split = 'test'
GROUP BY method
ORDER BY wape_pct;
```
Check that fixed_plan_reference ranks first; explain how positive and negative errors can cancel in signed error but not absolute error. Try adding SKU to SELECT and GROUP BY to investigate individual product errors. This SQL is an interview practice exercise, not an assertion the owner has executed it personally.
