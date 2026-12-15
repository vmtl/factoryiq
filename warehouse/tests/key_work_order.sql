select run_id, scenario_id, work_order_id, count(*) n
from {{ ref('stg_work_order') }}
group by run_id, scenario_id, work_order_id
having count(*) > 1
