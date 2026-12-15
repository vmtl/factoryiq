select run_id, scenario_id, local_date, count(*) n
from {{ ref('stg_fin_fixed_overhead_day') }}
group by run_id, scenario_id, local_date
having count(*) > 1
