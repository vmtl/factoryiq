select run_id, scenario_id, count(*) n
from {{ ref('stg_run_manifest') }}
group by run_id, scenario_id
having count(*) > 1
