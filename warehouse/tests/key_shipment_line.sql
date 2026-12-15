select run_id, scenario_id, shipment_id, line_id, count(*) n
from {{ ref('stg_shipment_line') }}
group by run_id, scenario_id, shipment_id, line_id
having count(*) > 1
