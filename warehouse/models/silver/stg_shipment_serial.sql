-- Typed Parquet or finance snapshot. No silent filtering or deduplication.
select * from {{ source('bronze', 'shipment_serial') }}
