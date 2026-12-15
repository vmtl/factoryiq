"""Cross-row checks for the isolated baseline pilot. No claims beyond tested scope."""
def validate(con):
    checks = {}
    def check(name, sql):
        n=con.execute(sql).fetchone()[0]
        checks[name]={"passed":n==0,"violations":n}
    check("nonempty_core", """SELECT count(*) FROM (
       SELECT count(*) n FROM unit UNION ALL SELECT count(*) FROM production_event
       UNION ALL SELECT count(*) FROM shipment_line UNION ALL SELECT count(*) FROM supplier_purchase_order
       UNION ALL SELECT count(*) FROM quality_event UNION ALL SELECT count(*) FROM maintenance_event
       UNION ALL SELECT count(*) FROM receipt_ack) WHERE n=0""")
    check("no_resource_overlap", """SELECT count(*) FROM (
       SELECT start_utc, lag(end_utc) OVER(PARTITION BY run_id,scenario_id,resource_id ORDER BY start_utc,event_id) prev
       FROM production_event) WHERE start_utc<prev""")
    check("no_employee_overlap", """SELECT count(*) FROM (
       SELECT start_utc, lag(end_utc) OVER(PARTITION BY run_id,scenario_id,employee_id ORDER BY start_utc,event_id) prev
       FROM production_event) WHERE start_utc<prev""")
    check("no_technician_overlap", """SELECT count(*) FROM (
       SELECT start_utc,lag(end_utc) OVER(PARTITION BY run_id,scenario_id,employee_id ORDER BY start_utc,maintenance_id) prev
       FROM maintenance_event) WHERE start_utc<prev""")
    check("no_maintenance_production_overlap", """SELECT count(*) FROM maintenance_event m JOIN production_event p
       USING(run_id,scenario_id,resource_id) WHERE m.start_utc<p.end_utc AND p.start_utc<m.end_utc""")
    check("no_serial_overlap", """SELECT count(*) FROM (
       SELECT start_utc,lag(end_utc) OVER(PARTITION BY run_id,scenario_id,serial_id ORDER BY start_utc,event_id) prev
       FROM production_event) WHERE start_utc<prev""")
    check("assigned_resource_and_shift", """SELECT count(*) FROM production_event p JOIN resource r USING(resource_id)
       JOIN employee e USING(employee_id) WHERE p.station_id<>r.station_id OR p.resource_id<>e.resource_id
       OR NOT EXISTS (SELECT 1 FROM shift_calendar s WHERE s.run_id=p.run_id AND s.scenario_id=p.scenario_id
       AND s.shift_id=e.shift_id AND ((p.start_utc>=s.start_utc AND p.end_utc<=s.start_utc+INTERVAL '240 minutes')
       OR (p.start_utc>=s.start_utc+INTERVAL '270 minutes' AND p.end_utc<=s.end_utc)))""")
    check("resource_state_overlap", """SELECT count(*) FROM (
       SELECT start_utc,lag(end_utc) OVER(PARTITION BY run_id,scenario_id,resource_id ORDER BY start_utc,event_id) prev
       FROM resource_state_event) WHERE start_utc<prev""")
    check("resource_state_calendar", """WITH a AS (SELECT resource_id,sum(date_diff('minute',start_utc,end_utc)) n,
       sum(CASE WHEN state='BREAK' THEN date_diff('minute',start_utc,end_utc) ELSE 0 END) b FROM resource_state_event GROUP BY resource_id),
       c AS (SELECT sum(date_diff('minute',start_utc,end_utc)) n,sum(date_diff('minute',start_utc,end_utc)-planned_minutes) b FROM shift_calendar)
       SELECT count(*) FROM resource r LEFT JOIN a USING(resource_id) CROSS JOIN c WHERE a.n IS DISTINCT FROM c.n OR a.b IS DISTINCT FROM c.b""")
    check("run_state_reconciliation", """WITH a AS (SELECT resource_id,sum(date_diff('minute',start_utc,end_utc)) n FROM resource_state_event WHERE state='RUN' GROUP BY resource_id),
       b AS (SELECT resource_id,sum(date_diff('minute',start_utc,end_utc)) n FROM production_event GROUP BY resource_id)
       SELECT count(*) FROM resource LEFT JOIN a USING(resource_id) LEFT JOIN b USING(resource_id) WHERE coalesce(a.n,0)<>coalesce(b.n,0)""")
    check("work_order_consistency", """SELECT count(*) FROM (
       SELECT w.work_order_id,w.planned_units,count(u.serial_id) n,count(*) FILTER(WHERE u.sku<>w.sku) wrong
       FROM work_order w LEFT JOIN unit u USING(run_id,scenario_id,work_order_id) GROUP BY w.work_order_id,w.planned_units
       ) WHERE n>planned_units OR wrong>0""")
    check("material_raw_nonnegative", """WITH a AS (SELECT lot_id,event_utc,sum(CASE WHEN to_state='RAW' THEN quantity ELSE 0 END
       - CASE WHEN from_state='RAW' THEN quantity ELSE 0 END) delta FROM material_movement GROUP BY lot_id,event_utc),
       b AS (SELECT sum(delta) OVER(PARTITION BY lot_id ORDER BY event_utc) balance FROM a) SELECT count(*) FROM b WHERE balance<0""")
    check("lot_receipt_reconcile", """SELECT count(*) FROM (SELECT l.lot_id,l.received_qty,
       coalesce(sum(m.quantity) FILTER(WHERE m.from_state IN ('OPENING','SUPPLIER') AND m.to_state='RAW'),0) q
       FROM material_lot l LEFT JOIN material_movement m USING(run_id,scenario_id,lot_id) GROUP BY l.lot_id,l.received_qty)
       WHERE q<>received_qty""")
    check("lot_total_conservation", """WITH m AS (SELECT lot_id,
       sum(CASE WHEN to_state='RAW' THEN quantity WHEN from_state='RAW' THEN -quantity ELSE 0 END) raw,
       sum(CASE WHEN to_state='WIP' THEN quantity WHEN from_state='WIP' THEN -quantity ELSE 0 END) wip,
       sum(CASE WHEN to_state IN ('FG_COMPONENT','SCRAP') THEN quantity ELSE 0 END) terminal
       FROM material_movement GROUP BY lot_id)
       SELECT count(*) FROM material_lot l LEFT JOIN m USING(lot_id) WHERE raw<0 OR wip<0 OR terminal<0
       OR coalesce(raw+wip+terminal,-1)<>received_qty""")
    check("bom_consumption", """WITH issued AS (SELECT serial_id,l.material_id,sum(m.quantity) q FROM material_movement m
       JOIN material_lot l USING(run_id,scenario_id,lot_id) WHERE m.from_state='RAW' AND m.to_state='WIP' GROUP BY serial_id,l.material_id),
       expected AS (SELECT u.serial_id,b.material_id,b.quantity q FROM unit u JOIN bom b USING(sku)
       WHERE b.issue_stage='START' OR u.disposition IN ('PACKED','SHIPPED'))
       SELECT count(*) FROM expected e FULL JOIN issued i USING(serial_id,material_id)
       WHERE e.q IS DISTINCT FROM i.q""")
    check("supplier_po_reconciliation", """SELECT count(*) FROM supplier_purchase_order p LEFT JOIN material_lot l
       ON p.run_id=l.run_id AND p.scenario_id=l.scenario_id AND p.received_lot_id=l.lot_id
       JOIN material m ON m.material_id=p.material_id
       WHERE p.supplier_id<>m.supplier_id OR (p.received_lot_id IS NOT NULL AND
       (l.received_qty<>p.ordered_qty OR l.material_id<>p.material_id OR l.received_utc<p.order_utc OR l.received_utc<>p.due_utc))""")
    check("quality_release_gate", """SELECT count(*) FROM unit u WHERE disposition IN ('PACKED','SHIPPED') AND (
       NOT EXISTS (SELECT 1 FROM quality_event q WHERE q.run_id=u.run_id AND q.scenario_id=u.scenario_id AND q.serial_id=u.serial_id
       AND q.station_id='QC' AND q.result='PASS') OR NOT EXISTS (SELECT 1 FROM production_event p WHERE p.run_id=u.run_id
       AND p.scenario_id=u.scenario_id AND p.serial_id=u.serial_id AND p.station_id='PKG' AND p.result='PASS'))""")
    check("terminal_unit_movement", """WITH x AS (SELECT serial_id,to_state,row_number() OVER(PARTITION BY serial_id ORDER BY event_utc DESC,movement_id DESC) rn FROM finished_goods_movement)
       SELECT count(*) FROM unit u LEFT JOIN x ON u.serial_id=x.serial_id AND x.rn=1 WHERE x.to_state IS DISTINCT FROM u.disposition""")
    check("ship_serial_count", """SELECT count(*) FROM (SELECT s.shipment_id,s.line_id,s.shipped_qty,count(x.serial_id) n
       FROM shipment_line s LEFT JOIN shipment_serial x USING(run_id,scenario_id,shipment_id,line_id)
       GROUP BY s.shipment_id,s.line_id,s.shipped_qty) WHERE n<>shipped_qty""")
    check("shipment_sku_and_release", """SELECT count(*) FROM shipment_serial x JOIN shipment_line s USING(run_id,scenario_id,shipment_id,line_id)
       JOIN unit u USING(run_id,scenario_id,serial_id) JOIN customer_order_line o ON s.run_id=o.run_id AND s.scenario_id=o.scenario_id
       AND s.order_id=o.order_id AND s.order_line_id=o.line_id
       WHERE s.sku<>u.sku OR s.sku<>o.sku OR u.disposition<>'SHIPPED' OR s.dispatch_utc<o.order_utc
       OR NOT EXISTS(SELECT 1 FROM production_event p WHERE p.run_id=u.run_id AND p.scenario_id=u.scenario_id
       AND p.serial_id=u.serial_id AND p.station_id='PKG' AND p.result='PASS' AND p.end_utc<=s.dispatch_utc)""")
    check("no_overship", """SELECT count(*) FROM (SELECT o.order_id,o.line_id,o.ordered_qty,coalesce(sum(s.shipped_qty),0) n
       FROM customer_order_line o LEFT JOIN shipment_line s ON o.run_id=s.run_id AND o.scenario_id=s.scenario_id
       AND o.order_id=s.order_id AND o.line_id=s.order_line_id GROUP BY o.order_id,o.line_id,o.ordered_qty) WHERE n>ordered_qty""")
    check("receipt_reconciliation", """SELECT count(*) FROM (SELECT s.shipment_id,s.line_id,s.shipped_qty,
       coalesce(sum(r.accepted_qty+r.rejected_qty),0) n,count(*) FILTER(WHERE r.receipt_utc<s.dispatch_utc) early
       FROM shipment_line s LEFT JOIN receipt_ack r ON s.run_id=r.run_id AND s.scenario_id=r.scenario_id
       AND s.shipment_id=r.shipment_id AND s.line_id=r.shipment_line_id GROUP BY s.shipment_id,s.line_id,s.shipped_qty)
       WHERE n>shipped_qty OR early>0""")
    check("no_ghost_orders", """SELECT (SELECT count(*) FROM customer_order_line WHERE customer_id='CUS-GW')
       +(SELECT count(*) FROM product WHERE ghost_sku IS NOT NULL)""")
    check("revenue_input_positive", "SELECT count(*) FROM customer_order_line WHERE unit_price_cents<=0")
    metrics={}
    for name,sql in {
       "planned_units":"SELECT sum(planned_units) FROM work_order",
       "started_units":"SELECT count(*) FROM unit",
       "released_units":"SELECT count(*) FROM unit WHERE disposition IN ('PACKED','SHIPPED')",
       "scrapped_units":"SELECT count(*) FROM unit WHERE disposition='SCRAP'",
       "ending_wip_units":"SELECT count(*) FROM unit WHERE disposition='WIP'",
       "ending_finished_goods_units":"SELECT count(*) FROM unit WHERE disposition='PACKED'",
       "demand_units":"SELECT sum(ordered_qty) FROM customer_order_line",
       "shipped_units":"SELECT sum(shipped_qty) FROM shipment_line",
       "received_units":"SELECT sum(accepted_qty) FROM receipt_ack",
       "production_events":"SELECT count(*) FROM production_event",
       "quality_events":"SELECT count(*) FROM quality_event",
       "maintenance_events":"SELECT count(*) FROM maintenance_event",
       "supplier_purchase_orders":"SELECT count(*) FROM supplier_purchase_order",
       "material_movements":"SELECT count(*) FROM material_movement",
       "resource_state_events":"SELECT count(*) FROM resource_state_event",
       "dispatch_revenue_cents":"""SELECT sum(s.shipped_qty*o.unit_price_cents) FROM shipment_line s JOIN customer_order_line o
           ON s.run_id=o.run_id AND s.scenario_id=o.scenario_id AND s.order_id=o.order_id AND s.order_line_id=o.line_id"""
    }.items(): metrics[name]=int(con.execute(sql).fetchone()[0] or 0)
    metrics["open_demand_units"]=metrics["demand_units"]-metrics["shipped_units"]
    metrics["in_transit_units"]=metrics["shipped_units"]-metrics["received_units"]
    return {"passed":all(c["passed"] for c in checks.values()),"source_type":"synthetic","checks":checks,"metrics":metrics}
