-- One production attempt per run/scenario/event_id; dimensional enrichment.
select e.run_id,e.scenario_id,e.source_type,e.event_id,e.serial_id,u.sku,p.family,p.variant,
 e.station_id,e.resource_id,e.employee_id,w.routing_revision,e.attempt,e.result,e.start_utc,e.end_utc,
 cast(timezone('America/Chicago',e.start_utc) as date) local_date,
 s.shift_id,date_diff('minute',e.start_utc,e.end_utc) actual_minutes,rt.standard_minutes ideal_minutes
from {{ ref('stg_production_event') }} e
join {{ ref('stg_unit') }} u using(run_id,scenario_id,serial_id)
join {{ ref('stg_work_order') }} w using(run_id,scenario_id,work_order_id)
join {{ ref('stg_product') }} p on p.sku=u.sku
join {{ ref('stg_routing') }} rt on rt.family=p.family and rt.revision=w.routing_revision and rt.station_id=e.station_id
join {{ ref('stg_shift_calendar') }} s on s.run_id=e.run_id and s.scenario_id=e.scenario_id
 and e.start_utc>=s.start_utc and e.end_utc<=s.end_utc
