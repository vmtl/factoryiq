WITH production AS (
      SELECT run_id,scenario_id,date_trunc('month',local_date)::DATE report_month,
      sum(planned_units) planned_units,sum(started_units) started_units,sum(released_units) released_units,
      sum(scrapped_units) scrapped_units,sum(shipped_units) shipped_units,
      arg_max(ending_wip_units,local_date) ending_wip_units,arg_max(ending_fg_units,local_date) ending_fg_units
      FROM {{ ref('mart_daily_production') }} GROUP BY ALL
    ), sales AS (
      SELECT s.run_id,s.scenario_id,date_trunc('month',timezone('America/Chicago',s.dispatch_utc))::DATE report_month,
      sum(u.revenue_cents) revenue_cents,sum(u.total_cost_cents) cogs_cents
      FROM {{ ref('stg_shipment_line') }} s JOIN {{ ref('stg_shipment_serial') }} x USING(run_id,scenario_id,shipment_id,line_id)
      JOIN {{ ref('stg_fin_unit_cost') }} u USING(run_id,scenario_id,serial_id) GROUP BY ALL
    ), scrap AS (
      SELECT f.run_id,f.scenario_id,date_trunc('month',timezone('America/Chicago',f.event_utc))::DATE report_month,
      sum(u.total_cost_cents) scrap_loss_cents
      FROM {{ ref('stg_finished_goods_movement') }} f JOIN {{ ref('stg_fin_unit_cost') }} u USING(run_id,scenario_id,serial_id)
      WHERE f.to_state='SCRAP' GROUP BY ALL
    ), payroll AS (
      SELECT run_id,scenario_id,date_trunc('month',local_date)::DATE report_month,
      sum(loaded_payroll_cents) loaded_payroll_cents,sum(period_payroll_cents) period_payroll_cents
      FROM {{ ref('stg_fin_payroll_day') }} GROUP BY ALL
    ), overhead AS (
      SELECT run_id,scenario_id,date_trunc('month',local_date)::DATE report_month,
      sum(fixed_overhead_cents) fixed_overhead_cents,sum(unallocated_cents) unallocated_fixed_cents
      FROM {{ ref('stg_fin_fixed_overhead_day') }} GROUP BY ALL
    ), a AS (
      SELECT p.*,coalesce(s.revenue_cents,0) revenue_cents,coalesce(s.cogs_cents,0) cogs_cents,
      coalesce(q.scrap_loss_cents,0) scrap_loss_cents,coalesce(w.loaded_payroll_cents,0) loaded_payroll_cents,
      coalesce(w.period_payroll_cents,0) period_payroll_cents,coalesce(o.fixed_overhead_cents,0) fixed_overhead_cents,
      coalesce(o.unallocated_fixed_cents,0) unallocated_fixed_cents
      FROM production p LEFT JOIN sales s USING(run_id,scenario_id,report_month)
      LEFT JOIN scrap q USING(run_id,scenario_id,report_month)
      LEFT JOIN payroll w USING(run_id,scenario_id,report_month)
      LEFT JOIN overhead o USING(run_id,scenario_id,report_month)
    )
    SELECT *,revenue_cents-cogs_cents gross_margin_cents,
    revenue_cents-cogs_cents-scrap_loss_cents-period_payroll_cents-unallocated_fixed_cents modeled_plant_operating_surplus_cents
    FROM a
