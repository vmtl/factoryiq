# Weekly demand forecasting and planning — proposed evaluation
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
