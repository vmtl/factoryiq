with u as (
 select run_id,scenario_id,sum(revenue_cents) revenue_cents,
 coalesce(sum(total_cost_cents) filter(where disposition='SHIPPED'),0) cogs_cents,
 coalesce(sum(total_cost_cents) filter(where disposition='SCRAP'),0) scrap_loss_cents,
 coalesce(sum(total_cost_cents) filter(where disposition='WIP'),0) ending_wip_cents,
 coalesce(sum(total_cost_cents) filter(where disposition='PACKED'),0) ending_fg_cents,
 sum(material_cents) material_issued_cents,sum(direct_labor_cents) assigned_direct_labor_cents,
 sum(variable_overhead_cents) variable_overhead_cents,sum(allocated_fixed_cents) allocated_fixed_cents
 from {{ ref('stg_fin_unit_cost') }} group by all
), r as (
 select run_id,scenario_id,sum(opening_cents) opening_raw_cents,sum(purchases_received_cents) purchases_received_cents,
 sum(closing_raw_cents) closing_raw_cents from {{ ref('mart_fin_raw_inventory') }} group by all
), p as (
 select run_id,scenario_id,sum(loaded_payroll_cents) loaded_payroll_cents,sum(period_payroll_cents) period_payroll_cents
 from {{ ref('stg_fin_payroll_day') }} group by all
), f as (
 select run_id,scenario_id,sum(fixed_overhead_cents) fixed_overhead_cents,sum(unallocated_cents) unallocated_fixed_cents
 from {{ ref('stg_fin_fixed_overhead_day') }} group by all
), a as (
 select u.*,r.* exclude(run_id,scenario_id),p.* exclude(run_id,scenario_id),f.* exclude(run_id,scenario_id),
 revenue_cents-cogs_cents gross_margin_cents,
 revenue_cents-cogs_cents-scrap_loss_cents-period_payroll_cents-unallocated_fixed_cents modeled_plant_operating_surplus_cents
 from u join r using(run_id,scenario_id) join p using(run_id,scenario_id) join f using(run_id,scenario_id)
)
select run_id,scenario_id,'synthetic' source_type,metric,amount_cents::bigint amount_cents
from a unpivot(amount_cents for metric in (
 revenue_cents,cogs_cents,scrap_loss_cents,ending_wip_cents,ending_fg_cents,opening_raw_cents,
 purchases_received_cents,closing_raw_cents,material_issued_cents,loaded_payroll_cents,assigned_direct_labor_cents,
 period_payroll_cents,variable_overhead_cents,fixed_overhead_cents,allocated_fixed_cents,unallocated_fixed_cents,
 gross_margin_cents,modeled_plant_operating_surplus_cents))
