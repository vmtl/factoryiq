-- Empty disposition categories must yield an explicit zero metric, never disappear in UNPIVOT.
with grouped as (
 select run_id,scenario_id,count(*) metric_rows,count(distinct metric) distinct_metrics,
 count(amount_cents) nonnull_amounts
 from {{ ref('mart_fin_plant_statement') }} group by all
)
select * from grouped where metric_rows<>18 or distinct_metrics<>18 or nonnull_amounts<>18
