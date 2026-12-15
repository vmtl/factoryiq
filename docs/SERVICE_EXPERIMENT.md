# Production planning and customer service — validated counterfactual v0.9

## Business question
The validated annual baseline shipped 20,577 of 20,995 ordered units (98.01% dispatch fill), but delivered only 412 of 1,548 matured order lines on time and in full (26.61% OTIF). Total annual released units fell short of demand. The discrepancy is a service-level problem, not evidence that all machinery is saturated. Balancing has 71.11% modeled OEE; overtime, equipment investment or supplier interventions are not yet justified. Determine whether modestly increasing planned output on existing equipment, and adjusting replenishment to support that plan, improves service and preserves modeled manufacturing margin.

## Experiment
Use exactly the annual source's order lines, including quantities, customer, SKU, timestamps, due times and prices. Retain annual seed and all resource, staffing, quality and lead-time policies. Compare 80 (control), 84 and 88 planned units per workday. The control must reproduce original production metrics, service and financial ledger exactly; all scenarios validate identical orders and demand, 27 positions and 10 workstations. Fixed demand is embedded in hashed scenario policy. Retain original RNG call even with fixed demand; changing throughput can alter the order of subsequent random draws, so failures and quality events are not perfectly matched between scenarios. Opening material stock and reorder targets scale with plan: this is a bundled production/replenishment policy test, not an isolated production-volume causal estimate.

Report delivery OTIF only on matured order lines, overall dispatch fill, ending backlog, closing raw/WIP/FG inventory value, opening stock requirement, scrap, modeled plant operating surplus and peak end-of-day WIP/FG. Due-month and SKU service diagnostics explain where missed dates accumulate. Keep prices, revenue recognition and cost allocation unchanged. One annual realization cannot establish robust optimality; repeat with alternate demand histories and independent operational seeds before choosing a real policy. No empirical market or actual factory performance. No additional equipment or payroll assumed; overhead and consumed labor/materials follow existing model. No external deployments or Ghost Warehouse modifications.

## Interview case
Start with discrepancy between aggregate fill rate and customer-level service. Explain why shipping a late order counts toward dispatch fill but not OTIF. Identify hypothesis, preserve demand and capacity assumptions, compare inventory/service/profit tradeoffs, and communicate limitations. Do not choose the most impressive output or report results before validation. Explain how this parallels an operations analyst's role: validating KPIs, diagnosing process constraints, testing a change and evaluating unintended consequences. This study is AI-assisted synthetic work; personally reproduce a scenario and explain the SQL and assumptions before presenting it as your technical proficiency.

## Validated results — December 15, 2026
[Successful run 49609608236](https://github.com/vmtl/factoryiq/actions/runs/49609608236), commit 2e0ab746b9e8dfed1f5548e3d67934c0901be1c1; comparison artifact 16914435323. All three scenario jobs and comparison passed. The control reproduced the source; every scenario used the exact 20,995 units of fixed demand.

| Metric | 80/day | 84/day | 88/day |
|---|---:|---:|---:|
| Released | 20,577 | 21,584 | 22,611 |
| Shipped | 20,577 | 20,880 | 20,995 |
| Scrap | 303 | 340 | 357 |
| Dispatch fill | 98.01% | 99.45% | 100.00% |
| OTIF (of 1,548 matured lines) | 412 (26.61%) | 1,229 (79.39%) | 1,546 (99.87%) |
| Open units | 418 | 115 | 0 |
| Closing finished goods | 0 | 704 | 1,616 |
| Closing total inventory | $112,604.50 | $372,027.22 | $624,157.98 |
| Opening raw materials | $289,122.00 | $305,144.00 | $317,163.50 |
| Revenue | $9,346,170.00 | $9,499,330.00 | $9,532,340.00 |
| Modeled operating surplus | $1,183,751.20 | $1,259,064.22 | $1,296,940.08 |

The 88/day policy achieves the highest service and modeled surplus in this run. Relative to 84/day, it increases OTIF by 20.48 percentage points, increases modeled surplus by $37,875.86 and increases closing inventory value by $252,130.76. Ending inventory is a balance-sheet amount, not an expense or annual cash flow; no financing, holding-cost, space constraint or obsolescence penalty is explicitly evaluated here. Do not treat the surplus increase as net project cash flow or conclude 88/day is optimal. A future demand-sensitive replenishment study and alternate seeds should examine this tradeoff. Initial CI failed because converting timezone-aware DuckDB timestamps to Python required an optional pytz dependency; canonical UTC strings fixed the order equality comparison without relaxing it.
