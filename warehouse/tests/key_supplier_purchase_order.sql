select run_id, scenario_id, po_id, count(*) n
from {{ ref('stg_supplier_purchase_order') }}
group by run_id, scenario_id, po_id
having count(*) > 1
