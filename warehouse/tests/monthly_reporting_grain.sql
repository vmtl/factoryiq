-- Each monthly mart has unique keys. Calendar-month flows are non-overlapping.
with violations as (
 select 'plant' as mart,count(*) n from {{ ref('mart_monthly_plant') }} group by run_id,scenario_id,report_month having count(*)<>1
 union all
 select 'station',count(*) from {{ ref('mart_monthly_station') }} group by run_id,scenario_id,report_month,station_id having count(*)<>1
 union all
 select 'due_service',count(*) from {{ ref('mart_due_month_service') }} group by run_id,scenario_id,due_month having count(*)<>1
)
select * from violations
