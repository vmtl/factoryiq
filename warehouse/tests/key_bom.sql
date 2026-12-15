select sku, revision, material_id, count(*) n
from {{ ref('stg_bom') }}
group by sku, revision, material_id
having count(*) > 1
