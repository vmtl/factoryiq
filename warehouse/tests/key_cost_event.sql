select run_id, scenario_id, cost_event_id, count(*) n
from {{ ref('stg_cost_event') }}
group by run_id, scenario_id, cost_event_id
having count(*) > 1
