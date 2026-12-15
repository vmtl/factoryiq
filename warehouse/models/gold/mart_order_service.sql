WITH receipts AS (
 SELECT s.run_id,s.scenario_id,s.order_id,s.order_line_id,
 sum(r.accepted_qty) accepted_qty,sum(r.rejected_qty) rejected_qty,
 sum(CASE WHEN r.receipt_utc<=o.due_utc THEN r.accepted_qty ELSE 0 END) accepted_by_due
 FROM {{ ref('stg_shipment_line') }} s JOIN {{ ref('stg_customer_order_line') }} o ON o.run_id=s.run_id AND o.scenario_id=s.scenario_id AND o.order_id=s.order_id AND o.line_id=s.order_line_id
 JOIN {{ ref('stg_receipt_ack') }} r ON r.run_id=s.run_id AND r.scenario_id=s.scenario_id AND r.shipment_id=s.shipment_id AND r.shipment_line_id=s.line_id
 GROUP BY ALL
), dispatch AS (
 SELECT s.run_id,s.scenario_id,s.order_id,s.order_line_id,sum(s.shipped_qty) shipped_qty,
 sum(CASE WHEN s.dispatch_utc<=o.due_utc THEN s.shipped_qty ELSE 0 END) dispatched_by_due,
 sum(s.shipped_qty*o.unit_price_cents) revenue_cents
 FROM {{ ref('stg_shipment_line') }} s JOIN {{ ref('stg_customer_order_line') }} o ON o.run_id=s.run_id AND o.scenario_id=s.scenario_id AND o.order_id=s.order_id AND o.line_id=s.order_line_id
 GROUP BY ALL
)
SELECT o.*,coalesce(d.shipped_qty,0) shipped_qty,coalesce(r.accepted_qty,0) accepted_qty,
 coalesce(r.rejected_qty,0) rejected_qty,coalesce(r.accepted_by_due,0) accepted_by_due,
 coalesce(d.dispatched_by_due,0) dispatched_by_due,coalesce(d.revenue_cents,0) dispatch_revenue_cents,
 o.ordered_qty-coalesce(d.shipped_qty,0) open_qty,
 coalesce(d.shipped_qty,0)-coalesce(r.accepted_qty,0)-coalesce(r.rejected_qty,0) in_transit_qty,
 o.due_utc<timezone('America/Chicago',CAST(m.end_date+1 AS TIMESTAMP)) AS matured,
 CASE WHEN o.due_utc<timezone('America/Chicago',CAST(m.end_date+1 AS TIMESTAMP))
 THEN coalesce(r.accepted_by_due,0)>=o.ordered_qty ELSE NULL END AS delivered_otif
FROM {{ ref('stg_customer_order_line') }} o JOIN {{ ref('stg_run_manifest') }} m USING(run_id,scenario_id)
LEFT JOIN dispatch d ON d.run_id=o.run_id AND d.scenario_id=o.scenario_id AND d.order_id=o.order_id AND d.order_line_id=o.line_id
LEFT JOIN receipts r ON r.run_id=o.run_id AND r.scenario_id=o.scenario_id AND r.order_id=o.order_id AND r.order_line_id=o.line_id
