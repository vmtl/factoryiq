SELECT l.run_id,l.scenario_id,l.material_id,mat.uom,
 sum(CASE WHEN m.from_state='OPENING' THEN m.quantity ELSE 0 END) opening_qty,
 sum(CASE WHEN m.from_state='SUPPLIER' THEN m.quantity ELSE 0 END) supplier_receipt_qty,
 sum(CASE WHEN m.to_state='RAW' THEN m.quantity WHEN m.from_state='RAW' THEN -m.quantity ELSE 0 END) raw_closing_qty,
 sum(CASE WHEN m.to_state='WIP' THEN m.quantity WHEN m.from_state='WIP' THEN -m.quantity ELSE 0 END) wip_closing_qty,
 sum(CASE WHEN m.to_state='FG_COMPONENT' THEN m.quantity ELSE 0 END) incorporated_qty,
 sum(CASE WHEN m.to_state='SCRAP' THEN m.quantity ELSE 0 END) scrap_qty
FROM {{ ref('stg_material_lot') }} l JOIN {{ ref('stg_material_movement') }} m USING(run_id,scenario_id,lot_id)
JOIN {{ ref('stg_material') }} mat USING(material_id) GROUP BY ALL
