select run_id, scenario_id, maintenance_id, count(*) n
from {{ ref('stg_maintenance_event') }}
group by run_id, scenario_id, maintenance_id
having count(*) > 1
