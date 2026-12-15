SELECT run_id,scenario_id,customer_id,count(*) order_lines,sum(ordered_qty) ordered_qty,
 sum(shipped_qty) shipped_qty,sum(accepted_qty) accepted_qty,sum(rejected_qty) rejected_qty,
 sum(open_qty) open_qty,sum(in_transit_qty) in_transit_qty,sum(dispatch_revenue_cents) dispatch_revenue_cents,
 count(*) FILTER(WHERE matured) matured_order_lines,count(*) FILTER(WHERE delivered_otif) otif_order_lines,
 count(*) FILTER(WHERE delivered_otif)::DOUBLE/nullif(count(*) FILTER(WHERE matured),0) delivery_otif,
 sum(shipped_qty)::DOUBLE/nullif(sum(ordered_qty),0) dispatch_fill_rate
FROM {{ ref('mart_order_service') }} GROUP BY ALL
