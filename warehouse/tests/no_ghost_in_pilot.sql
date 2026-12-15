select * from {{ ref('stg_customer_order_line') }} where customer_id='CUS-GW'
