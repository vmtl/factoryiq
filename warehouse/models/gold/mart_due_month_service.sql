-- Cohort by promised delivery month, not dispatch or receipt month.
-- Unmatured order lines remain visible but do not enter the OTIF denominator.
SELECT run_id,scenario_id,date_trunc('month',timezone('America/Chicago',due_utc))::DATE due_month,
 count(*) order_lines,count(*) FILTER(WHERE matured) matured_lines,
 count(*) FILTER(WHERE delivered_otif) otif_lines,
 sum(ordered_qty) ordered_units,sum(shipped_qty) shipped_units,
 sum(open_qty) open_units,sum(in_transit_qty) in_transit_units,
 count(*) FILTER(WHERE delivered_otif)::DOUBLE/nullif(count(*) FILTER(WHERE matured),0) delivery_otif
FROM {{ ref('mart_order_service') }}
GROUP BY ALL
