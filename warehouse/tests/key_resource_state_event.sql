select run_id, scenario_id, event_id, count(*) n
from {{ ref('stg_resource_state_event') }}
group by run_id, scenario_id, event_id
having count(*) > 1
