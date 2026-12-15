SELECT *,run_minutes::DOUBLE/nullif(planned_minutes,0) availability,
 ideal_minutes::DOUBLE/nullif(run_minutes,0) performance,
 first_pass_ideal_minutes::DOUBLE/nullif(ideal_minutes,0) weighted_quality,
 first_pass_ideal_minutes::DOUBLE/nullif(planned_minutes,0) oee,
 first_pass_operations::DOUBLE/nullif(first_attempts,0) first_pass_yield,
 ideal_minutes>run_minutes AS performance_exception
FROM {{ ref('int_resource_shift_base') }}
