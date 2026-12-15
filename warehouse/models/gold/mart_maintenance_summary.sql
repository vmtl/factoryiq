SELECT run_id,scenario_id,resource_id,kind,count(*) event_count,
 sum(date_diff('minute',start_utc,end_utc)) technician_minutes
FROM {{ ref('stg_maintenance_event') }} GROUP BY ALL
