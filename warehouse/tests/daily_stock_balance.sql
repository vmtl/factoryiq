select * from {{ ref('mart_daily_production') }} where ending_wip_units<0 or ending_fg_units<0
