select run_id, scenario_id, movement_id, count(*) n
from {{ ref('stg_finished_goods_movement') }}
group by run_id, scenario_id, movement_id
having count(*) > 1
