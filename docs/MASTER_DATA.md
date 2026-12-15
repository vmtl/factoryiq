# Mack-Arthur Turbo Systems — manufacturing master data
Design v0.2.0 | All values are invented simulation parameters, not market quotes, engineering specifications or measured performance.

Six sellable SKUs, 19 purchased material IDs, 46 BOM lines, five fictional upstream suppliers, ten resources and 27 staffed positions. Compact and large variants use separate components. Each sellable unit is an EA; a purchased kit is one EA, not its constituent piece count. CHRA is a sellable assembly, not a purchased intermediate in this pilot. Full turbo and CHRA share purchased components. Issue all nonpackaging BOM items at START; issue packaging only at PKG. This simplified issue model treats all issued components as consumed or recorded in scrap/WIP, not reusable unless explicitly returned. No technical fitment, tolerance or manufacturing instructions.

## Standard materials and assumed selling price
| SKU | BOM material cost (USD) | Assumed selling price (USD) |
|---|---:|---:|
| WP-TC-SS-01 | 270.50 | 420.00 |
| WP-TC-SS-02 | 333.00 | 510.00 |
| WP-TC-TS-01 | 282.50 | 490.00 |
| WP-TC-TS-02 | 348.00 | 590.00 |
| WP-CH-01 | 139.00 | 250.00 |
| WP-CH-02 | 172.50 | 310.00 |
Material-only spread is not profit. Cost model uses integer cents for source parameters, paid shift labor plus 25% burden, $650/workday fixed overhead and $9/resource running hour variable overhead. Track actual consumption, rework and scrap; reconcile capitalized vs period cost; avoid counting assigned labor twice. Model all customers with price list initially; no Ghost Warehouse retail prices reused.

## Equipment and workforce
Resources have assumed failure intervals, repair durations and preventive maintenance intervals; these are inputs for simulation, not reliability estimates. One operator per resource per shift; two material handlers and two shift leads across shifts; three daytime support roles. Day support shift 08:00–16:00, 480 paid minutes. Breaks are excluded from production availability but assumed paid. Maintenance must not overlap production, and a single technician cannot repair two resources simultaneously; pilot may queue repairs across shifts. No claim of physically validated rates.

## Supply and demand
Upstream suppliers are distinct from Ghost Warehouse supplier SUP-003. Lead times are proposed calendar-day assumptions, not observations. Initial stock, reorder policy, demand allocation and opening WIP must be set before simulation. Three fictional active customers; Ghost Warehouse is inactive until its SKU mapping is established. No historical turbo order claims. The 80/day target remains a planning target, not guaranteed output.

## Gate
Validate BOM coverage, supplier references, positive costs, staffing and resource references, schema creation, and no Ghost SKU mapping before starting simulation. Then implement finite-resource scheduling, inventory reconciliation, event generation and a one-month pilot.
