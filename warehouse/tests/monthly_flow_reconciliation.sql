with daily as (
 select run_id,scenario_id,sum(planned_units) planned_units,sum(started_units) started_units,
 sum(released_units) released_units,sum(scrapped_units) scrapped_units,sum(shipped_units) shipped_units,
 arg_max(ending_wip_units,local_date) wip,arg_max(ending_fg_units,local_date) fg
 from {{ ref('mart_daily_production') }} group by all
), monthly as (
 select run_id,scenario_id,sum(planned_units) planned_units,sum(started_units) started_units,
 sum(released_units) released_units,sum(scrapped_units) scrapped_units,sum(shipped_units) shipped_units,
 arg_max(ending_wip_units,report_month) wip,arg_max(ending_fg_units,report_month) fg
 from {{ ref('mart_monthly_plant') }} group by all
)
(select * from daily except all select * from monthly)
union all
(select * from monthly except all select * from daily)
