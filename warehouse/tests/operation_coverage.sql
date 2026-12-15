select e.run_id,e.scenario_id,e.event_id from {{ ref('stg_production_event') }} e
left join {{ ref('mart_operation_fact') }} f using(run_id,scenario_id,event_id)
group by e.run_id,e.scenario_id,e.event_id having count(f.event_id)<>1
