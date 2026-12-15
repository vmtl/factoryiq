SELECT c.run_id,c.scenario_id,u.sku,u.disposition,c.cost_type,
 sum(c.amount_cents) tracked_cost_cents,count(*) event_count
FROM {{ ref('stg_cost_event') }} c LEFT JOIN {{ ref('stg_unit') }} u USING(run_id,scenario_id,serial_id) GROUP BY ALL
