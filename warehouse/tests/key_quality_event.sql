select run_id, scenario_id, inspection_id, count(*) n
from {{ ref('stg_quality_event') }}
group by run_id, scenario_id, inspection_id
having count(*) > 1
