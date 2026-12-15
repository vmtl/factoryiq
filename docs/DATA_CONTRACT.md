# FactoryIQ v0.2 — initial logical data contract
Logical contract; initial physical schema staged in sql/001_schema.sql. Runtime ingestion and validation remain unimplemented. All IDs are stable text except timestamps and numeric measures. Every fact carries run_id, scenario_id and source_type=synthetic; keys and joins must be scoped to run/scenario. UTC event timestamps plus facility-local shift/date derived from America/Chicago. Quantities use explicit UOM (EA, SET, KG as applicable); never aggregate incompatible units. USD monetary amounts use decimal precision, not binary floating point.

| Entity | Grain / key | Required relationships and measures |
|---|---|---|
| product | one sellable SKU | family, variant, optional ghost_sku |
| material_supplier | one fictional upstream supplier | currency, lead time |
| material | one purchased component/material ID | UOM, standard cost, preferred upstream supplier |
| bom | SKU + revision + material | quantity per unit, effective date, UOM |
| work_center | one station type | resource count, planned minutes |
| resource | one physical workstation | work_center_id |
| routing | SKU/family + revision + sequence | work_center_id, standard minutes |
| employee | one fictional role/position ID | shift assignment, hourly rate |
| customer | one customer ID | channel, synthetic flag |
| shift_calendar | facility + local date + shift | start/end UTC, planned minutes |
| customer_order_line | order ID + line ID | customer, SKU, ordered quantity, due timestamp |
| work_order | work order ID | SKU, BOM/routing revisions, planned units, release timestamp |
| unit | serial ID | work_order_id, SKU, disposition |
| production_event | event ID | serial, operation, resource, start/end, result, attempt |
| resource_state_event | event ID | resource, start/end, state, reason |
| material_lot | lot ID | material, received quantity, receipt timestamp |
| material_movement | movement ID | lot/material, quantity, from/to state, work order or serial |
| quality_event | inspection ID | serial, operation/attempt, result, defect code, timestamp |
| finished_goods_movement | movement ID | serial, SKU, from/to state, event timestamp |
| shipment_line | shipment ID + line ID | order line, SKU, shipped quantity, dispatch timestamp |
| shipment_serial | shipment ID + line ID + serial | released unit traceability |
| receipt_ack | receipt ID + line ID | shipment line, accepted/rejected quantity, timestamp |
| telemetry | resource + timestamp + sensor | value, unit, simulated operating condition |
| cost_event | cost event ID | work order/serial or period, cost type, amount USD |
| run_manifest | run ID + scenario ID | seed, config hash, version, time range |

## Acceptance invariants
- Unique keys, non-null required fields, valid foreign keys and allowed state transitions.
- Each serial follows its revisioned route; rework attempts preserve chronology. No resource time overlaps; planned and unplanned state durations reconcile to the modeled calendar. Shift capacity cannot be exceeded by assigning the same operator/resource twice.
- Each lot opening + receipts − issues − other outbound movements = closing balance (with transfers represented once per side); no negative balances. WIP and finished goods reconcile opening + inflow − outflow. Unit outcomes are mutually exclusive at each checkpoint; rework is not new output.
- Only released, packed serials may ship once; shipment quantities equal linked serial count, never exceed open order quantity; receipts cannot precede dispatch or exceed shipped quantity; outstanding/in-transit units explicit.
- Record planned time, run time, ideal cycle minutes, total and first-pass good count per resource/shift. For mixed SKU OEE use ideal minutes weighted by units; availability=run/planned, performance=total ideal minutes/run, quality=good ideal minutes/total ideal minutes (weighted); also report ordinary first-pass yield by units. Zero denominators return null. Never hide >100% performance exceptions. No aggregated line OEE from averaging station percentages.
- Separate modeled costs from revenue, and record recognition policy; never equate Ghost Warehouse retail price with manufacturer revenue.
- Seed, config version/hash, run time range and schema version accompany outputs; same inputs produce equivalent normalized records.

## Ghost Warehouse contract boundary
Mack-Arthur is the division, not a new Ghost Warehouse supplier. Use supplier_code SUP-003 from the existing supplier master and distinguish manufacturer from distributor channel. All proposed WP-* SKUs have null ghost_sku until a separately versioned mapping is approved. No existing GH-* SKU is reused. A future order/receipt exchange needs explicit warehouse purchase_order_id, line_id, SKU, supplier_code, UOM, ordered/shipped/received quantities, order/due/dispatch/receipt timestamps, unit purchase price USD and scenario/run provenance. Allow partial receipts and in-transit quantity. Existing history is unchanged; integration begins in an isolated replay with synthetic new demand. No assumption that any prior Ghost Warehouse purchases involved turbos.

## Physical implementation notes
One immutable master-data snapshot per database; run_manifest identifies the configuration hash. The physical schema uses integer USD cents for monetary facts and decimal material quantities. FK and CHECK constraints are necessary but not sufficient: chronology, SKU consistency, routing revision validity, quantities across rows and state reconciliation require subsequent validation queries. The initial schema does not yet implement supplier purchase orders, detailed WIP ledger, operator scheduling or preventive maintenance events as separate entities; expand before claiming full pilot readiness.
