-- FactoryIQ KPI layer v0.4. All facts are synthetic, scoped by run/scenario.
CREATE SCHEMA IF NOT EXISTS analytics;

CREATE OR REPLACE VIEW analytics.resource_shift_base AS
WITH grid AS (
 SELECT s.run_id,s.scenario_id,s.local_date,s.shift_id,s.start_utc,s.end_utc,s.planned_minutes,
        r.resource_id,r.station_id
 FROM shift_calendar s CROSS JOIN resource r
), state_minutes AS (
 SELECT g.run_id,g.scenario_id,g.local_date,g.shift_id,g.resource_id,
   sum(date_diff('minute',greatest(g.start_utc,e.start_utc),least(g.end_utc,e.end_utc))) AS calendar_minutes,
   sum(CASE WHEN e.state='RUN' THEN date_diff('minute',greatest(g.start_utc,e.start_utc),least(g.end_utc,e.end_utc)) ELSE 0 END) AS run_minutes,
   sum(CASE WHEN e.state='IDLE' THEN date_diff('minute',greatest(g.start_utc,e.start_utc),least(g.end_utc,e.end_utc)) ELSE 0 END) AS idle_minutes,
   sum(CASE WHEN e.state='DOWN' THEN date_diff('minute',greatest(g.start_utc,e.start_utc),least(g.end_utc,e.end_utc)) ELSE 0 END) AS down_minutes,
   sum(CASE WHEN e.state='MAINT' THEN date_diff('minute',greatest(g.start_utc,e.start_utc),least(g.end_utc,e.end_utc)) ELSE 0 END) AS maintenance_minutes,
   sum(CASE WHEN e.state='BREAK' THEN date_diff('minute',greatest(g.start_utc,e.start_utc),least(g.end_utc,e.end_utc)) ELSE 0 END) AS break_minutes
 FROM grid g JOIN resource_state_event e ON e.run_id=g.run_id AND e.scenario_id=g.scenario_id AND e.resource_id=g.resource_id
   AND e.start_utc<g.end_utc AND e.end_utc>g.start_utc
 GROUP BY ALL
), operations AS (
 SELECT g.run_id,g.scenario_id,g.local_date,g.shift_id,g.resource_id,
   count(*) AS operation_attempts, count(*) FILTER(WHERE p.attempt=1) AS first_attempts,
   count(*) FILTER(WHERE p.attempt=1 AND p.result='PASS') AS first_pass_operations,
   count(*) FILTER(WHERE p.result='FAIL') AS failed_attempts,
   sum(date_diff('minute',p.start_utc,p.end_utc)) AS event_run_minutes,
   sum(rt.standard_minutes) AS ideal_minutes,
   sum(CASE WHEN p.attempt=1 AND p.result='PASS' THEN rt.standard_minutes ELSE 0 END) AS first_pass_ideal_minutes
 FROM grid g JOIN production_event p ON p.run_id=g.run_id AND p.scenario_id=g.scenario_id AND p.resource_id=g.resource_id
   AND p.start_utc>=g.start_utc AND p.end_utc<=g.end_utc
 JOIN unit u ON u.run_id=p.run_id AND u.scenario_id=p.scenario_id AND u.serial_id=p.serial_id
 JOIN work_order w ON w.run_id=u.run_id AND w.scenario_id=u.scenario_id AND w.work_order_id=u.work_order_id
 JOIN product pr ON pr.sku=u.sku
 JOIN routing rt ON rt.family=pr.family AND rt.revision=w.routing_revision AND rt.station_id=p.station_id
 GROUP BY ALL
)
SELECT g.run_id,g.scenario_id,g.local_date,g.shift_id,g.resource_id,g.station_id,g.planned_minutes,
 coalesce(s.calendar_minutes,0) calendar_minutes,coalesce(s.run_minutes,0) run_minutes,
 coalesce(s.idle_minutes,0) idle_minutes,coalesce(s.down_minutes,0) down_minutes,
 coalesce(s.maintenance_minutes,0) maintenance_minutes,coalesce(s.break_minutes,0) break_minutes,
 coalesce(o.operation_attempts,0) operation_attempts,coalesce(o.first_attempts,0) first_attempts,
 coalesce(o.first_pass_operations,0) first_pass_operations,coalesce(o.failed_attempts,0) failed_attempts,
 coalesce(o.event_run_minutes,0) event_run_minutes,coalesce(o.ideal_minutes,0) ideal_minutes,
 coalesce(o.first_pass_ideal_minutes,0) first_pass_ideal_minutes
FROM grid g LEFT JOIN state_minutes s USING(run_id,scenario_id,local_date,shift_id,resource_id)
LEFT JOIN operations o USING(run_id,scenario_id,local_date,shift_id,resource_id);

CREATE OR REPLACE VIEW analytics.resource_shift AS
SELECT *,run_minutes::DOUBLE/nullif(planned_minutes,0) availability,
 ideal_minutes::DOUBLE/nullif(run_minutes,0) performance,
 first_pass_ideal_minutes::DOUBLE/nullif(ideal_minutes,0) weighted_quality,
 first_pass_ideal_minutes::DOUBLE/nullif(planned_minutes,0) oee,
 first_pass_operations::DOUBLE/nullif(first_attempts,0) first_pass_yield,
 ideal_minutes>run_minutes AS performance_exception
FROM analytics.resource_shift_base;

CREATE OR REPLACE VIEW analytics.station_month AS
WITH a AS (
 SELECT run_id,scenario_id,station_id,sum(planned_minutes) planned_minutes,sum(run_minutes) run_minutes,
 sum(idle_minutes) idle_minutes,sum(down_minutes) down_minutes,sum(maintenance_minutes) maintenance_minutes,
 sum(ideal_minutes) ideal_minutes,sum(first_pass_ideal_minutes) first_pass_ideal_minutes,
 sum(operation_attempts) operation_attempts,sum(first_attempts) first_attempts,
 sum(first_pass_operations) first_pass_operations,sum(failed_attempts) failed_attempts
 FROM analytics.resource_shift_base GROUP BY ALL
)
SELECT a.*,w.name station_name,run_minutes::DOUBLE/nullif(planned_minutes,0) availability,
 ideal_minutes::DOUBLE/nullif(run_minutes,0) performance,
 first_pass_ideal_minutes::DOUBLE/nullif(ideal_minutes,0) weighted_quality,
 first_pass_ideal_minutes::DOUBLE/nullif(planned_minutes,0) oee,
 first_pass_operations::DOUBLE/nullif(first_attempts,0) first_pass_yield,
 ideal_minutes>run_minutes AS performance_exception
FROM a JOIN work_center w USING(station_id);

CREATE OR REPLACE VIEW analytics.quality_by_sku AS
WITH q AS (
 SELECT run_id,scenario_id,serial_id,count(*) FILTER(WHERE result='FAIL') failures
 FROM quality_event GROUP BY ALL
)
SELECT u.run_id,u.scenario_id,u.sku,p.family,count(*) started_units,
 count(*) FILTER(WHERE disposition IN ('PACKED','SHIPPED')) released_units,
 count(*) FILTER(WHERE disposition='SCRAP') scrapped_units,
 count(*) FILTER(WHERE disposition='WIP') ending_wip_units,
 count(*) FILTER(WHERE disposition IN ('PACKED','SHIPPED') AND coalesce(q.failures,0)=0) first_pass_released_units,
 count(*) FILTER(WHERE coalesce(q.failures,0)>0) units_with_quality_failure,
 count(*) FILTER(WHERE disposition IN ('PACKED','SHIPPED') AND coalesce(q.failures,0)>0) recovered_units,
 count(*) FILTER(WHERE disposition IN ('PACKED','SHIPPED') AND coalesce(q.failures,0)=0)::DOUBLE/
 nullif(count(*) FILTER(WHERE disposition IN ('PACKED','SHIPPED','SCRAP')),0) AS completed_cohort_first_pass_yield
FROM unit u JOIN product p USING(sku) LEFT JOIN q USING(run_id,scenario_id,serial_id)
GROUP BY ALL;

CREATE OR REPLACE VIEW analytics.daily_production AS
WITH cal AS (
 SELECT m.run_id,m.scenario_id,CAST(g.day AS DATE) local_date
 FROM run_manifest m CROSS JOIN LATERAL generate_series(m.start_date,m.end_date,INTERVAL '1 day') g(day)
), w AS (
 SELECT run_id,scenario_id,CAST(timezone('America/Chicago',release_utc) AS DATE) local_date,
 sum(planned_units) planned_units FROM work_order GROUP BY ALL
), f AS (
 SELECT run_id,scenario_id,CAST(timezone('America/Chicago',event_utc) AS DATE) local_date,
 count(*) FILTER(WHERE to_state='WIP') started_units,
 count(*) FILTER(WHERE to_state='PACKED') released_units,
 count(*) FILTER(WHERE to_state='SCRAP') scrapped_units,
 count(*) FILTER(WHERE to_state='SHIPPED') shipped_units
 FROM finished_goods_movement GROUP BY ALL
)
SELECT c.*,coalesce(w.planned_units,0) planned_units,coalesce(f.started_units,0) started_units,
 coalesce(f.released_units,0) released_units,coalesce(f.scrapped_units,0) scrapped_units,coalesce(f.shipped_units,0) shipped_units,
 sum(coalesce(f.started_units,0)-coalesce(f.released_units,0)-coalesce(f.scrapped_units,0))
 OVER(PARTITION BY c.run_id,c.scenario_id ORDER BY c.local_date ROWS UNBOUNDED PRECEDING) ending_wip_units,
 sum(coalesce(f.released_units,0)-coalesce(f.shipped_units,0))
 OVER(PARTITION BY c.run_id,c.scenario_id ORDER BY c.local_date ROWS UNBOUNDED PRECEDING) ending_fg_units
FROM cal c LEFT JOIN w USING(run_id,scenario_id,local_date) LEFT JOIN f USING(run_id,scenario_id,local_date);

CREATE OR REPLACE VIEW analytics.order_service AS
WITH receipts AS (
 SELECT s.run_id,s.scenario_id,s.order_id,s.order_line_id,
 sum(r.accepted_qty) accepted_qty,sum(r.rejected_qty) rejected_qty,
 sum(CASE WHEN r.receipt_utc<=o.due_utc THEN r.accepted_qty ELSE 0 END) accepted_by_due
 FROM shipment_line s JOIN customer_order_line o ON o.run_id=s.run_id AND o.scenario_id=s.scenario_id AND o.order_id=s.order_id AND o.line_id=s.order_line_id
 JOIN receipt_ack r ON r.run_id=s.run_id AND r.scenario_id=s.scenario_id AND r.shipment_id=s.shipment_id AND r.shipment_line_id=s.line_id
 GROUP BY ALL
), dispatch AS (
 SELECT s.run_id,s.scenario_id,s.order_id,s.order_line_id,sum(s.shipped_qty) shipped_qty,
 sum(CASE WHEN s.dispatch_utc<=o.due_utc THEN s.shipped_qty ELSE 0 END) dispatched_by_due,
 sum(s.shipped_qty*o.unit_price_cents) revenue_cents
 FROM shipment_line s JOIN customer_order_line o ON o.run_id=s.run_id AND o.scenario_id=s.scenario_id AND o.order_id=s.order_id AND o.line_id=s.order_line_id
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
FROM customer_order_line o JOIN run_manifest m USING(run_id,scenario_id)
LEFT JOIN dispatch d ON d.run_id=o.run_id AND d.scenario_id=o.scenario_id AND d.order_id=o.order_id AND d.order_line_id=o.line_id
LEFT JOIN receipts r ON r.run_id=o.run_id AND r.scenario_id=o.scenario_id AND r.order_id=o.order_id AND r.order_line_id=o.line_id;

CREATE OR REPLACE VIEW analytics.customer_service AS
SELECT run_id,scenario_id,customer_id,count(*) order_lines,sum(ordered_qty) ordered_qty,
 sum(shipped_qty) shipped_qty,sum(accepted_qty) accepted_qty,sum(rejected_qty) rejected_qty,
 sum(open_qty) open_qty,sum(in_transit_qty) in_transit_qty,sum(dispatch_revenue_cents) dispatch_revenue_cents,
 count(*) FILTER(WHERE matured) matured_order_lines,count(*) FILTER(WHERE delivered_otif) otif_order_lines,
 count(*) FILTER(WHERE delivered_otif)::DOUBLE/nullif(count(*) FILTER(WHERE matured),0) delivery_otif,
 sum(shipped_qty)::DOUBLE/nullif(sum(ordered_qty),0) dispatch_fill_rate
FROM analytics.order_service GROUP BY ALL;

CREATE OR REPLACE VIEW analytics.material_balance AS
SELECT l.run_id,l.scenario_id,l.material_id,mat.uom,
 sum(CASE WHEN m.from_state='OPENING' THEN m.quantity ELSE 0 END) opening_qty,
 sum(CASE WHEN m.from_state='SUPPLIER' THEN m.quantity ELSE 0 END) supplier_receipt_qty,
 sum(CASE WHEN m.to_state='RAW' THEN m.quantity WHEN m.from_state='RAW' THEN -m.quantity ELSE 0 END) raw_closing_qty,
 sum(CASE WHEN m.to_state='WIP' THEN m.quantity WHEN m.from_state='WIP' THEN -m.quantity ELSE 0 END) wip_closing_qty,
 sum(CASE WHEN m.to_state='FG_COMPONENT' THEN m.quantity ELSE 0 END) incorporated_qty,
 sum(CASE WHEN m.to_state='SCRAP' THEN m.quantity ELSE 0 END) scrap_qty
FROM material_lot l JOIN material_movement m USING(run_id,scenario_id,lot_id)
JOIN material mat USING(material_id) GROUP BY ALL;

CREATE OR REPLACE VIEW analytics.maintenance_summary AS
SELECT run_id,scenario_id,resource_id,kind,count(*) event_count,
 sum(date_diff('minute',start_utc,end_utc)) technician_minutes
FROM maintenance_event GROUP BY ALL;

CREATE OR REPLACE VIEW analytics.tracked_cost AS
SELECT c.run_id,c.scenario_id,u.sku,u.disposition,c.cost_type,
 sum(c.amount_cents) tracked_cost_cents,count(*) event_count
FROM cost_event c LEFT JOIN unit u USING(run_id,scenario_id,serial_id) GROUP BY ALL;
