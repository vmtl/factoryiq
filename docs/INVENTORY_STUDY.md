# Constrained weekly inventory and production planning — validated study
## Business assignment
The fixed-rate annual experiment improved customer service but increased closing stock. The weekly forecasting study suggested calibration buffers. Can a simple inventory-aware planning rule reduce backlog without producing unnecessary stock under the same planning constraints? This separate replay covers 13 test weeks starting September 29, 2025. All policies use the same exact ordered demand from the validated warehouse. The opening stock and outstanding dispatch backlog are derived from events strictly before the cutoff; opening WIP is disclosed but not carried in this weekly abstraction. Shipment arrivals/OTIF are not modeled. Fixed 80 and 88 daily start policies are weekly planning controls, not replays of the annual minute-level experiment.

## Policies and constraints
Fixed 80 and 88/day request the existing SKU mixes × five days. Three adaptive policies request enough starts for prior backlog + forecast + buffer minus starting finished stock; divide by pre-cutoff completion yield and round upward. Buffers are either zero or q80/q90 from the previously validated forecasting study. At the start of every week, allocate one start at a time subject to 440 starts/week, each station's standard minutes budget (80% of five-day nominal resource minutes, explicitly assumed reserve for downtime and rework), and 500 pre-dispatch finished units. Storage is conservative: reserve one slot for each allocated start, even though some units may fail. These caps are proposed scenario assumptions, not observed warehouse space or validated throughput. Prioritize uncovered prior backorders, then forecast demand, then buffer; sort by shortage and stable SKU tie-break. Fixed controls also respect the same caps. This heuristic is transparent but not a global optimizer. Do not use future test demand in allocation.

The yield proxy is the ratio of released to released-plus-scrapped serials by SKU using only terminal movement events before the first holdout week. It excludes unfinished units and is held constant across all policies, rounded down to integer good units each week. It is not a stochastic yield process. Actual booked demand is revealed for settlement after allocation. All simulated good units are available for weekly dispatch; ship prior backlog before current demand. Carry ending finished stock and backlog into next week. Material availability, purchasing/lead time, daily arrival and release timing, WIP and individual order lines are not modeled; this is not an actual feasible schedule or a full supply-chain digital twin.

## Decision metrics
Compare starts, released proxy, unshipped backlog, stock, cumulative end-of-week FG and backlog unit-weeks, fraction of newly booked units dispatched in the same week (not order-line OTIF), and capacity usage. Evaluate illustrative carrying cost of $1 per FG unit-week with shortage exposure weights of $2/$5/$10/$20 per backlog unit-week. These are sensitivity scores, not validated dollar costs, margin or profit; no incremental manufacturing cost is included. A manager would add verified cost inputs, capacity, materials and service requirements before choosing. Do not tune policy on the test outcomes and call it a new out-of-sample result.

## Evidence and reproducibility
Use warehouse run 49632249877 and forecast run 49634163554. Verify source DB digest and exact held-out order quantities. Allocate before actual demand settlement; validate common opening state, exact demand, start and storage budgets, station standard-minute bounds, row/weekly/horizon conservation and carryover. No edits to existing factory source data or Ghost Warehouse. CI exports SKU/week, policy/week, station plan, policy summaries, cost sensitivity and JSON validation.
```sh
python -m unittest discover -s inventory -p 'test_*.py' -v
python inventory/run.py --warehouse build/warehouse-source --forecast build/forecast-source --out build/inventory
```

## Interview exercise
Start with the managerial trade-off: service versus stock. Explain the difference between ordered, planned starts, released, shipped and backordered units. Explain how netting available inventory avoids repeated overproduction, why one constrained station can invalidate a production plan, and how a backlog carries forward. Explain the one-week calculation, the prior-only yield and forecasts, and the illustrative cost assumptions. Do not call the greedy rule a proven optimizer or the proxy actual OTIF. Reproduce the policy comparison and trace one SKU over consecutive weeks yourself.

## Executed evidence — December 15, 2026
[Successful run 49636008680](https://github.com/vmtl/factoryiq/actions/runs/49636008680), commit 38611e2bb200a505557da1674249f4ef9bcaecf8, artifact 16925345693 (expires January 14, 2027). Six unit tests and 18 study checks passed, including common source digest, exact demand, opening state, 390 unique SKU/week/policy rows, station/stock/start caps and horizon balance. All policies start with 334 dispatch backorders, zero FG and zero WIP, then encounter the same 5,214 new units. Pre-cutoff completion yields range 98.19–98.90%. Capacity caps are 440 starts/week, 500 pre-dispatch FG slots (conservatively reserving one per start) and station standard-minute budgets (e.g., 3,600 balancing and 3,600 testing minutes). No source mutation.

| Policy | Starts | Shipped (includes prior backlog) | Ending backlog | Ending FG | Current demand same-week dispatch | Backlog unit-weeks | FG unit-weeks |
|---|---:|---:|---:|---:|---:|---:|---:|
| fixed_80 | 5200 | 5083 | 465 | 0 | 15.96% | 5315 | 0 |
| fixed_88 | 5701 | 5493 | 55 | 78 | 63.06% | 2106 | 321 |
| net_forecast | 5677 | 5535 | 13 | 15 | 64.71% | 1840 | 31 |
| net_q80 | 5700 | 5542 | 6 | 30 | 64.88% | 1831 | 54 |
| net_q90 | 5709 | 5545 | 3 | 36 | 64.94% | 1828 | 60 |

The adaptive q90 policy ends with three backordered units versus 55 for fixed 88 (94.55% fewer) and 36 FG versus 78 (53.85% fewer) while allocating 5,709 rather than 5,701 starts (eight more). The policy prioritizes SKU-level net demand rather than simply raising total capacity. Same-week unit dispatch improved only from 63.06% to 64.94%; clearing initial backorders takes time. The ending backlog metric alone would hide that. q90 also carries more stock and uses more starts than net_forecast; 3 versus 13 ending backorders, 36 versus 15 FG, 5,709 versus 5,677 starts. Do not call q90 optimal or imply all orders were shipped on time.

### Illustrative sensitivity score, not actual costs
Holding proxy $1 per FG unit-week, with each listed backlog penalty per backlog unit-week.

| Policy | $2 | $5 | $10 | $20 |
|---|---:|---:|---:|---:|
| fixed_80 | $10,630 | $26,575 | $53,150 | $106,300 |
| fixed_88 | $4,533 | $10,851 | $21,381 | $42,441 |
| net_forecast | $3,711 | $9,231 | $18,431 | $36,831 |
| net_q80 | $3,716 | $9,209 | $18,364 | $36,674 |
| net_q90 | $3,716 | $9,200 | $18,340 | $36,620 |

At the $2 assumption, net_forecast is lowest ($3,711 vs $3,716 for q80/q90, essentially tied); at $5, $10 and $20, q90 is lowest among these candidates, with no incremental start cost or actual inventory value included. This demonstrates decision sensitivity, not realized savings or firm recommendations. More scenarios and physical scheduling/material replay are needed to support any policy adoption. Do not use the annual minute-level 88/day OTIF or finance results as if they came from this weekly model.

### Interview exercise: reconstruct the comparison
Run from the extracted artifact:
```sql
SELECT policy,
       SUM(allocated_starts) AS starts,
       SUM(shipped_units) AS shipped,
       ARG_MAX(ending_backlog, week_start) AS ending_backlog,
       ARG_MAX(ending_fg, week_start) AS ending_fg,
       SUM(ending_backlog) AS backlog_unit_weeks,
       SUM(ending_fg) AS fg_unit_weeks
FROM read_csv_auto('policy_week.csv')
GROUP BY policy
ORDER BY ending_backlog;
```
Do not sum stock snapshots to calculate closing inventory: sums represent unit-weeks, arg_max selects the final week. For a follow-up, filter sku_week.csv by one SKU, sort by policy/week, and verify one stock and backlog balance manually. Explain how the earlier validated forecast differs from this allocation exercise. Say which tasks you actually executed yourself. This query is provided for practice, not a claim of personal independent implementation.
