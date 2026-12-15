select * from {{ ref('mart_quality_by_sku') }} where started_units<>released_units+scrapped_units+ending_wip_units or released_units<>first_pass_released_units+recovered_units
