select run_id, scenario_id, order_id, line_id, count(*) n
from {{ ref('stg_customer_order_line') }}
group by run_id, scenario_id, order_id, line_id
having count(*) > 1
