select run_id, scenario_id, lot_id, count(*) n
from {{ ref('stg_material_lot') }}
group by run_id, scenario_id, lot_id
having count(*) > 1
