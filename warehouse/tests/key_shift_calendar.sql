select run_id, scenario_id, local_date, shift_id, count(*) n
from {{ ref('stg_shift_calendar') }}
group by run_id, scenario_id, local_date, shift_id
having count(*) > 1
