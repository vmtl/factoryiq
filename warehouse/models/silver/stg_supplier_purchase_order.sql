-- Typed Parquet or finance snapshot. No silent filtering or deduplication.
select * from {{ source('bronze', 'supplier_purchase_order') }}
