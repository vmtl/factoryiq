select u.* from {{ ref('stg_unit') }} u left join {{ ref('stg_work_order') }} w using(run_id,scenario_id,work_order_id)
where w.work_order_id is null or w.sku<>u.sku
