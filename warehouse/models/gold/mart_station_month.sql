WITH a AS (
 SELECT run_id,scenario_id,station_id,sum(planned_minutes) planned_minutes,sum(run_minutes) run_minutes,
 sum(idle_minutes) idle_minutes,sum(down_minutes) down_minutes,sum(maintenance_minutes) maintenance_minutes,
 sum(ideal_minutes) ideal_minutes,sum(first_pass_ideal_minutes) first_pass_ideal_minutes,
 sum(operation_attempts) operation_attempts,sum(first_attempts) first_attempts,
 sum(first_pass_operations) first_pass_operations,sum(failed_attempts) failed_attempts
 FROM {{ ref('int_resource_shift_base') }} GROUP BY ALL
)
SELECT a.*,w.name station_name,run_minutes::DOUBLE/nullif(planned_minutes,0) availability,
 ideal_minutes::DOUBLE/nullif(run_minutes,0) performance,
 first_pass_ideal_minutes::DOUBLE/nullif(ideal_minutes,0) weighted_quality,
 first_pass_ideal_minutes::DOUBLE/nullif(planned_minutes,0) oee,
 first_pass_operations::DOUBLE/nullif(first_attempts,0) first_pass_yield,
 ideal_minutes>run_minutes AS performance_exception
FROM a JOIN {{ ref('stg_work_center') }} w USING(station_id)
