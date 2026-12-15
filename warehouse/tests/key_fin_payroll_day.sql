select run_id, scenario_id, local_date, employee_id, count(*) n
from {{ ref('stg_fin_payroll_day') }}
group by run_id, scenario_id, local_date, employee_id
having count(*) > 1
