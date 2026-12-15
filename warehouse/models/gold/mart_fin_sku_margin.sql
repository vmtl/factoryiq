select run_id,scenario_id,sku,count(*) filter(where disposition='SHIPPED') shipped_units,
 sum(revenue_cents) revenue_cents,
 sum(case when disposition='SHIPPED' then total_cost_cents else 0 end) cogs_cents,
 sum(revenue_cents)-sum(case when disposition='SHIPPED' then total_cost_cents else 0 end) gross_margin_cents,
 sum(case when disposition='SCRAP' then total_cost_cents else 0 end) scrap_loss_cents,
 sum(case when disposition='WIP' then total_cost_cents else 0 end) ending_wip_cents,
 sum(case when disposition='PACKED' then total_cost_cents else 0 end) ending_fg_cents
from {{ ref('stg_fin_unit_cost') }} group by all
