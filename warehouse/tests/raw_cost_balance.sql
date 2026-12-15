select * from {{ ref('mart_fin_raw_inventory') }} where opening_cents+purchases_received_cents<>issued_cents+closing_raw_cents or closing_raw_cents<0
