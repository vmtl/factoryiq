select x.run_id,x.scenario_id,l.material_id,
 sum(case when x.from_state='OPENING' then x.quantity*l.unit_cost_cents else 0 end)::bigint opening_cents,
 sum(case when x.from_state='SUPPLIER' then x.quantity*l.unit_cost_cents else 0 end)::bigint purchases_received_cents,
 sum(case when x.from_state='RAW' and x.to_state='WIP' then x.quantity*l.unit_cost_cents else 0 end)::bigint issued_cents,
 sum(case when x.to_state='RAW' then x.quantity*l.unit_cost_cents when x.from_state='RAW' then -x.quantity*l.unit_cost_cents else 0 end)::bigint closing_raw_cents
from {{ ref('stg_material_movement') }} x join {{ ref('stg_material_lot') }} l using(run_id,scenario_id,lot_id)
group by all
