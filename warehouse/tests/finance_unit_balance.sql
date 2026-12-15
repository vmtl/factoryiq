select * from {{ ref('stg_fin_unit_cost') }} where total_cost_cents<>material_cents+direct_labor_cents+variable_overhead_cents+allocated_fixed_cents
