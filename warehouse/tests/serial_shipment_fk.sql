select x.* from {{ ref('stg_shipment_serial') }} x left join {{ ref('stg_unit') }} u using(run_id,scenario_id,serial_id)
left join {{ ref('stg_shipment_line') }} s using(run_id,scenario_id,shipment_id,line_id)
where u.serial_id is null or s.shipment_id is null or s.sku<>u.sku or u.disposition<>'SHIPPED'
