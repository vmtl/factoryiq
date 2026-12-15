select run_id, scenario_id, shipment_id, line_id, serial_id, count(*) n
from {{ ref('stg_shipment_serial') }}
group by run_id, scenario_id, shipment_id, line_id, serial_id
having count(*) > 1
