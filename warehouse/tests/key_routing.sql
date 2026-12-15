select family, revision, sequence, count(*) n
from {{ ref('stg_routing') }}
group by family, revision, sequence
having count(*) > 1
