-- Typed Parquet or finance snapshot. No silent filtering or deduplication.
select * from {{ source('bronze', 'material_supplier') }}
