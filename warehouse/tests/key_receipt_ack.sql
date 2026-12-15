select run_id, scenario_id, receipt_id, line_id, count(*) n
from {{ ref('stg_receipt_ack') }}
group by run_id, scenario_id, receipt_id, line_id
having count(*) > 1
