select * from {{ ref('mart_resource_shift') }} where planned_minutes<>run_minutes+idle_minutes+down_minutes+maintenance_minutes or run_minutes<>event_run_minutes or performance_exception
