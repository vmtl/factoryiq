SELECT run_id,scenario_id,date_trunc('month',local_date)::DATE report_month,station_id,
      sum(planned_minutes) planned_minutes,sum(run_minutes) run_minutes,sum(down_minutes) down_minutes,
      sum(maintenance_minutes) maintenance_minutes,sum(ideal_minutes) ideal_minutes,
      sum(first_pass_ideal_minutes) first_pass_ideal_minutes,
      sum(run_minutes)::DOUBLE/nullif(sum(planned_minutes),0) availability,
      sum(ideal_minutes)::DOUBLE/nullif(sum(run_minutes),0) performance,
      sum(first_pass_ideal_minutes)::DOUBLE/nullif(sum(ideal_minutes),0) weighted_quality,
      sum(first_pass_ideal_minutes)::DOUBLE/nullif(sum(planned_minutes),0) oee
      FROM {{ ref('mart_resource_shift') }} GROUP BY ALL
