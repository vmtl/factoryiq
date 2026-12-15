select b.* from {{ ref('stg_bom') }} b left join {{ ref('stg_material') }} m using(material_id) left join {{ ref('stg_product') }} p using(sku)
where m.material_id is null or p.sku is null or b.uom<>m.uom or b.quantity<=0
