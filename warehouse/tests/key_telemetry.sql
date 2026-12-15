select run_id, scenario_id, resource_id, event_utc, sensor, count(*) n
from {{ ref('stg_telemetry') }}
group by run_id, scenario_id, resource_id, event_utc, sensor
having count(*) > 1
