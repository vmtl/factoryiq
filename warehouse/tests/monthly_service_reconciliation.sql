with detail as (
 select run_id,scenario_id,count(*) order_lines,count(*) filter(where matured) matured_lines,
 count(*) filter(where delivered_otif) otif_lines,sum(ordered_qty) ordered_units,
 sum(shipped_qty) shipped_units,sum(open_qty) open_units,sum(in_transit_qty) in_transit_units
 from {{ ref('mart_order_service') }} group by all
), monthly as (
 select run_id,scenario_id,sum(order_lines) order_lines,sum(matured_lines) matured_lines,
 sum(otif_lines) otif_lines,sum(ordered_units) ordered_units,sum(shipped_units) shipped_units,
 sum(open_units) open_units,sum(in_transit_units) in_transit_units
 from {{ ref('mart_due_month_service') }} group by all
)
(select * from detail except all select * from monthly)
union all
(select * from monthly except all select * from detail)
