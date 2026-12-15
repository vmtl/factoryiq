# Mack-Arthur Turbo Systems — management cost accounting v0.5
Validated accounting layer for the December 2025 synthetic baseline. Source: successful analytics run [49568030199](https://github.com/vmtl/factoryiq/actions/runs/49568030199), original manufacturing run [49553803965](https://github.com/vmtl/factoryiq/actions/runs/49553803965). One synthetic run, no production writes. Verify the config hash against the source run manifest. Copy the analytical DB; don't change original.

## Cost flow
All monetary facts in integer USD cents. Raw-material opening balance and supplier receipts are valued at lot unit costs; issue into WIP is a transfer, not immediate expense. Source material/direct labor/variable overhead entries reconstructed independently from material movements and production events. Original event rounding is retained. Paid payroll assumes all scheduled 27 positions work 480 paid minutes on each applicable workday with 25% burden; no overtime or absence. Direct labor already in unit cost is deducted from total loaded payroll, avoiding double count. Remaining support and idle payroll is expensed for this simplified model.

Fixed overhead $650 per modeled workday, allocated at normal capacity (all resource planned minutes; 9,000 per workday). Each operation is assigned a proportion of the daily amount using cumulative cent rounding; unallocated overhead expensed. Variable overhead $9 per operating resource hour. No new replacement materials in rework; actual additional labor and overhead remain with serial. Source costs are classified by closing disposition: WIP, packed finished goods, shipped COGS, scrapped loss. No opening WIP or FG. Dispatch recognition matches charter; revenue derived from each unique shipped serial and associated order price. All scrap loss presented separately below gross margin for management reporting. This is not GAAP/IFRS reporting or an audited statement.

## Reconciliation gates
Raw opening + receipts = issued + closing. Issued material + direct labor + variable overhead + allocated fixed = COGS + scrap + closing WIP + closing FG. Loaded payroll = assigned direct + remaining payroll. Fixed = allocated + unallocated. Complete modeled plant cost pool = all inventory/cost dispositions plus period payroll and unallocated overhead. Gross margin = dispatch revenue − COGS. Modeled plant operating surplus = gross margin − scrap − period payroll − unallocated fixed. Verify against analytics totals and source costs. The unit/employee/resource/day grains remain traceable.

## Scope
This is a manufacturing management-cost model, not full-company profitability. Does not model freight, selling/admin, rent/depreciation beyond the synthetic overhead allowance, financing, tax, returns, receivables/payables, cash flow or impairment. Purchases received are not cash payments. No real costs, margins or prices implied. Do not equate the modeled plant operating surplus with net income. CI pins the validated analytics artifact; rebuild from pinned source if expired. Outputs finance DB, seven CSV tables/views, validation JSON. No Ghost Warehouse changes.
 
## Executed evidence — December 15, 2026
Successful [finance run 49569282706](https://github.com/vmtl/factoryiq/actions/runs/49569282706), source commit dccf03ce72facb89f9c2cafb661f486bc8bba1e5, artifact 16895576425. 28/28 checks passed. First attempt failed on DuckDB reserved alias; corrected and rerun without relaxing checks.

| Metric | USD |
|---|---:|
| Dispatch revenue | 814600.00 |
| COGS | 578925.70 |
| Gross margin | 235674.30 |
| Scrap loss | 6418.32 |
| Remaining loaded payroll | 117875.59 |
| Unallocated fixed overhead | 7421.64 |
| Modeled plant operating surplus | 103958.75 |
| Closing raw inventory | 110451.00 |
| Closing WIP | 2685.14 |
| Closing packed FG | 5936.46 |

Gross margin 28.9313%; modeled plant operating margin 12.7619%. All figures synthetic and within defined cost scope, not net income. Full report and underlying data available in the successful artifact. No independent desktop or production deployment validation.
