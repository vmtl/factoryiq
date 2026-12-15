-- Typed Parquet or finance snapshot. No silent filtering or deduplication.
select * from {{ source('bronze', 'finished_goods_movement') }}
