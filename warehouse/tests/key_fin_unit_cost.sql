select run_id, scenario_id, serial_id, count(*) n
from {{ ref('stg_fin_unit_cost') }}
group by run_id, scenario_id, serial_id
having count(*) > 1
