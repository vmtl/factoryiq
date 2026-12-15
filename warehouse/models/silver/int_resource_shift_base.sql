WITH grid AS (
 SELECT s.run_id,s.scenario_id,s.local_date,s.shift_id,s.start_utc,s.end_utc,s.planned_minutes,
        r.resource_id,r.station_id
 FROM {{ ref('stg_shift_calendar') }} s CROSS JOIN {{ ref('stg_resource') }} r
), state_minutes AS (
 SELECT g.run_id,g.scenario_id,g.local_date,g.shift_id,g.resource_id,
   sum(date_diff('minute',greatest(g.start_utc,e.start_utc),least(g.end_utc,e.end_utc))) AS calendar_minutes,
   sum(CASE WHEN e.state='RUN' THEN date_diff('minute',greatest(g.start_utc,e.start_utc),least(g.end_utc,e.end_utc)) ELSE 0 END) AS run_minutes,
   sum(CASE WHEN e.state='IDLE' THEN date_diff('minute',greatest(g.start_utc,e.start_utc),least(g.end_utc,e.end_utc)) ELSE 0 END) AS idle_minutes,
   sum(CASE WHEN e.state='DOWN' THEN date_diff('minute',greatest(g.start_utc,e.start_utc),least(g.end_utc,e.end_utc)) ELSE 0 END) AS down_minutes,
   sum(CASE WHEN e.state='MAINT' THEN date_diff('minute',greatest(g.start_utc,e.start_utc),least(g.end_utc,e.end_utc)) ELSE 0 END) AS maintenance_minutes,
   sum(CASE WHEN e.state='BREAK' THEN date_diff('minute',greatest(g.start_utc,e.start_utc),least(g.end_utc,e.end_utc)) ELSE 0 END) AS break_minutes
 FROM grid g JOIN {{ ref('stg_resource_state_event') }} e ON e.run_id=g.run_id AND e.scenario_id=g.scenario_id AND e.resource_id=g.resource_id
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
 FROM grid g JOIN {{ ref('stg_production_event') }} p ON p.run_id=g.run_id AND p.scenario_id=g.scenario_id AND p.resource_id=g.resource_id
   AND p.start_utc>=g.start_utc AND p.end_utc<=g.end_utc
 JOIN {{ ref('stg_unit') }} u ON u.run_id=p.run_id AND u.scenario_id=p.scenario_id AND u.serial_id=p.serial_id
 JOIN {{ ref('stg_work_order') }} w ON w.run_id=u.run_id AND w.scenario_id=u.scenario_id AND w.work_order_id=u.work_order_id
 JOIN {{ ref('stg_product') }} pr ON pr.sku=u.sku
 JOIN {{ ref('stg_routing') }} rt ON rt.family=pr.family AND rt.revision=w.routing_revision AND rt.station_id=p.station_id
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
LEFT JOIN operations o USING(run_id,scenario_id,local_date,shift_id,resource_id)
