WITH cal AS (
 SELECT m.run_id,m.scenario_id,CAST(g.day AS DATE) local_date
 FROM {{ ref('stg_run_manifest') }} m CROSS JOIN LATERAL generate_series(m.start_date,m.end_date,INTERVAL '1 day') g(day)
), w AS (
 SELECT run_id,scenario_id,CAST(timezone('America/Chicago',release_utc) AS DATE) local_date,
 sum(planned_units) planned_units FROM {{ ref('stg_work_order') }} GROUP BY ALL
), f AS (
 SELECT run_id,scenario_id,CAST(timezone('America/Chicago',event_utc) AS DATE) local_date,
 count(*) FILTER(WHERE to_state='WIP') started_units,
 count(*) FILTER(WHERE to_state='PACKED') released_units,
 count(*) FILTER(WHERE to_state='SCRAP') scrapped_units,
 count(*) FILTER(WHERE to_state='SHIPPED') shipped_units
 FROM {{ ref('stg_finished_goods_movement') }} GROUP BY ALL
)
SELECT c.*,coalesce(w.planned_units,0) planned_units,coalesce(f.started_units,0) started_units,
 coalesce(f.released_units,0) released_units,coalesce(f.scrapped_units,0) scrapped_units,coalesce(f.shipped_units,0) shipped_units,
 sum(coalesce(f.started_units,0)-coalesce(f.released_units,0)-coalesce(f.scrapped_units,0))
 OVER(PARTITION BY c.run_id,c.scenario_id ORDER BY c.local_date ROWS UNBOUNDED PRECEDING) ending_wip_units,
 sum(coalesce(f.released_units,0)-coalesce(f.shipped_units,0))
 OVER(PARTITION BY c.run_id,c.scenario_id ORDER BY c.local_date ROWS UNBOUNDED PRECEDING) ending_fg_units
FROM cal c LEFT JOIN w USING(run_id,scenario_id,local_date) LEFT JOIN f USING(run_id,scenario_id,local_date)
