WITH q AS (
 SELECT run_id,scenario_id,serial_id,count(*) FILTER(WHERE result='FAIL') failures
 FROM {{ ref('stg_quality_event') }} GROUP BY ALL
)
SELECT u.run_id,u.scenario_id,u.sku,p.family,count(*) started_units,
 count(*) FILTER(WHERE disposition IN ('PACKED','SHIPPED')) released_units,
 count(*) FILTER(WHERE disposition='SCRAP') scrapped_units,
 count(*) FILTER(WHERE disposition='WIP') ending_wip_units,
 count(*) FILTER(WHERE disposition IN ('PACKED','SHIPPED') AND coalesce(q.failures,0)=0) first_pass_released_units,
 count(*) FILTER(WHERE coalesce(q.failures,0)>0) units_with_quality_failure,
 count(*) FILTER(WHERE disposition IN ('PACKED','SHIPPED') AND coalesce(q.failures,0)>0) recovered_units,
 count(*) FILTER(WHERE disposition IN ('PACKED','SHIPPED') AND coalesce(q.failures,0)=0)::DOUBLE/
 nullif(count(*) FILTER(WHERE disposition IN ('PACKED','SHIPPED','SCRAP')),0) AS completed_cohort_first_pass_yield
FROM {{ ref('stg_unit') }} u JOIN {{ ref('stg_product') }} p USING(sku) LEFT JOIN q USING(run_id,scenario_id,serial_id)
GROUP BY ALL
