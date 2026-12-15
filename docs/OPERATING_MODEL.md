# Mack-Arthur Plant 01 — proposed operating model
Mack-Arthur Turbo Systems, a division of Williams Performance (SUP-003).
Design v0.2.0 | 2026-12-15 | All quantities, cycle times and staffing below are synthetic design assumptions, not empirical manufacturing specifications.

## Scope
One fictional aftermarket turbocharger finishing and assembly plant. Purchase cast housings, rotating components, bearings and hardware; do not simulate foundry operations, wheel casting or real engineering qualification. A single-scroll and a twin-scroll unit are both single turbochargers with different turbine housing configurations. Replacement CHRAs are separate sellable assemblies. Six proposed SKUs, two generic variants per family; no verified vehicle fitment.

## Layout and flow
Receiving → raw material storage → housing finishing (full turbo only) → rotor/CHRA assembly → balance → full turbo assembly (full turbo only) → functional test → quality release → packaging → finished goods → dispatch.
Housing finishing and rotor assembly may later run in parallel; pilot treats the full-turbo route as sequential for scheduling simplicity. CHRA skips housing finishing and full turbo assembly. Failed units move to quality hold; controlled rework returns to the relevant operation and requires retest, or scrap is recorded. No failed or unreleased serial may ship. This is a conceptual manufacturing flow, not real build instructions.

## Shifts and staffing
A: 06:00–14:00; B: 14:00–22:00 local time. 30 minutes of excluded break per shift yields 450 planned minutes per station per shift. Weekdays only; pilot does not model holiday exceptions. Ten production operators plus material handler and shift lead per shift, 24 shift positions total assuming distinct crews; three daytime support positions (maintenance, planning and quality engineering), 27 modeled headcount before absence coverage. Ten production resources/workstations (not all are machines). No shared operator double booking. Staffing and capacity may be revised after pilot.

## Nominal mixed-product capacity
Assumed mix: 45% single-scroll, 35% twin-scroll, 20% CHRA. Theoretical daily station capacity = floor(parallel resources × 900 planned minutes / weighted minutes per finished unit). Skipped operations contribute zero minutes. Excludes changeovers, breakdowns, yield losses, starvation, queues and material constraints. Not a throughput prediction.

| Work center | Parallel resources | Theoretical units/day at fixed mix |
|---|---:|---:|
| Housing precision finishing | 2 | 151 |
| Rotor/CHRA assembly | 2 | 180 |
| Balancing | 1 | 112 |
| Full turbo assembly | 2 | 174 |
| Final functional test | 1 | 113 |
| Final inspection and release | 1 | 225 |
| Packaging | 1 | 236 |

Balancing is the initial nominal bottleneck at 112 units/day. Set a provisional planning target of 80 released units/day (all customers combined), not a promise or Ghost Warehouse demand assumption. Validate with finite-resource simulation and changeovers.

## Business process and accounting boundaries
Customer order → material availability check → work order → material issue → serial/lot genealogy → production and inspection → release → shipment → customer receipt acknowledgement. Opening balances are explicit; material use, WIP, scrap, rework, finished goods and shipments must reconcile. Model raw material purchase costs, labor and overhead separately; rework cost remains attached to the unit, and scrap is not counted twice. Ghost Warehouse supplier master lead time, OTD target and order minimum remain inherited assumptions, not plant manufacturing cycle times or measured results.

## First pilot
December 1–31, 2025 (23 weekdays before holiday exclusions). Generate a deterministic event history only after data contract review and BOM/quantity assumptions. Pilot tests conservation, resource overlap, routing order, quality gates, and order fulfillment. No production database or catalog changes to Ghost Warehouse.
