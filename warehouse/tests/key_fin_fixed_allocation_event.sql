select run_id, scenario_id, event_id, count(*) n
from {{ ref('stg_fin_fixed_allocation_event') }}
group by run_id, scenario_id, event_id
having count(*) > 1
