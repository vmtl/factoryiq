-- Complete calendar × SKU spine, so a genuine no-order day is an explicit zero.
-- Demand is booked order quantity, never units shipped or customer due date.
WITH calendar AS (
    SELECT CAST(g.day AS DATE) local_date
    FROM silver.stg_run_manifest m
    CROSS JOIN LATERAL generate_series(m.start_date,m.end_date,INTERVAL '1 day') g(day)
), daily AS (
    SELECT CAST(timezone('America/Chicago',order_utc) AS DATE) local_date,
           sku,sum(ordered_qty) ordered_units,count(*) order_lines
    FROM silver.stg_customer_order_line
    GROUP BY ALL
), dense AS (
    SELECT c.local_date,p.sku,p.family,
           coalesce(d.ordered_units,0) ordered_units,coalesce(d.order_lines,0) order_lines
    FROM calendar c CROSS JOIN silver.stg_product p
    LEFT JOIN daily d ON d.local_date=c.local_date AND d.sku=p.sku
)
SELECT CAST(date_trunc('week',local_date) AS DATE) week_start,sku,family,
       count(*) observed_days,sum(ordered_units) ordered_units,sum(order_lines) order_lines
FROM dense
GROUP BY ALL
ORDER BY week_start,sku
