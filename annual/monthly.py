"""Monthly management reports from continuous annual facts; no reset at month boundaries."""
import json
from pathlib import Path
import duckdb

def build_monthly(out):
    path=out/"finance/factoryiq_finance.duckdb"
    con=duckdb.connect(str(path))
    con.execute("SET TimeZone='UTC'")
    con.execute("CREATE SCHEMA IF NOT EXISTS annual")
    con.execute("""CREATE OR REPLACE TABLE annual.monthly_plant AS
    WITH production AS (
      SELECT run_id,scenario_id,date_trunc('month',local_date)::DATE report_month,
      sum(planned_units) planned_units,sum(started_units) started_units,sum(released_units) released_units,
      sum(scrapped_units) scrapped_units,sum(shipped_units) shipped_units,
      arg_max(ending_wip_units,local_date) ending_wip_units,arg_max(ending_fg_units,local_date) ending_fg_units
      FROM analytics.daily_production GROUP BY ALL
    ), sales AS (
      SELECT s.run_id,s.scenario_id,date_trunc('month',timezone('America/Chicago',s.dispatch_utc))::DATE report_month,
      sum(u.revenue_cents) revenue_cents,sum(u.total_cost_cents) cogs_cents
      FROM shipment_line s JOIN shipment_serial x USING(run_id,scenario_id,shipment_id,line_id)
      JOIN finance.unit_cost u USING(run_id,scenario_id,serial_id) GROUP BY ALL
    ), scrap AS (
      SELECT f.run_id,f.scenario_id,date_trunc('month',timezone('America/Chicago',f.event_utc))::DATE report_month,
      sum(u.total_cost_cents) scrap_loss_cents
      FROM finished_goods_movement f JOIN finance.unit_cost u USING(run_id,scenario_id,serial_id)
      WHERE f.to_state='SCRAP' GROUP BY ALL
    ), payroll AS (
      SELECT run_id,scenario_id,date_trunc('month',local_date)::DATE report_month,
      sum(loaded_payroll_cents) loaded_payroll_cents,sum(period_payroll_cents) period_payroll_cents
      FROM finance.payroll_day GROUP BY ALL
    ), overhead AS (
      SELECT run_id,scenario_id,date_trunc('month',local_date)::DATE report_month,
      sum(fixed_overhead_cents) fixed_overhead_cents,sum(unallocated_cents) unallocated_fixed_cents
      FROM finance.fixed_overhead_day GROUP BY ALL
    ), a AS (
      SELECT p.*,coalesce(s.revenue_cents,0) revenue_cents,coalesce(s.cogs_cents,0) cogs_cents,
      coalesce(q.scrap_loss_cents,0) scrap_loss_cents,coalesce(w.loaded_payroll_cents,0) loaded_payroll_cents,
      coalesce(w.period_payroll_cents,0) period_payroll_cents,coalesce(o.fixed_overhead_cents,0) fixed_overhead_cents,
      coalesce(o.unallocated_fixed_cents,0) unallocated_fixed_cents
      FROM production p LEFT JOIN sales s USING(run_id,scenario_id,report_month)
      LEFT JOIN scrap q USING(run_id,scenario_id,report_month)
      LEFT JOIN payroll w USING(run_id,scenario_id,report_month)
      LEFT JOIN overhead o USING(run_id,scenario_id,report_month)
    )
    SELECT *,revenue_cents-cogs_cents gross_margin_cents,
    revenue_cents-cogs_cents-scrap_loss_cents-period_payroll_cents-unallocated_fixed_cents modeled_plant_operating_surplus_cents
    FROM a""")
    con.execute("""CREATE OR REPLACE TABLE annual.monthly_station AS
      SELECT run_id,scenario_id,date_trunc('month',local_date)::DATE report_month,station_id,
      sum(planned_minutes) planned_minutes,sum(run_minutes) run_minutes,sum(down_minutes) down_minutes,
      sum(maintenance_minutes) maintenance_minutes,sum(ideal_minutes) ideal_minutes,
      sum(first_pass_ideal_minutes) first_pass_ideal_minutes,
      sum(run_minutes)::DOUBLE/nullif(sum(planned_minutes),0) availability,
      sum(ideal_minutes)::DOUBLE/nullif(sum(run_minutes),0) performance,
      sum(first_pass_ideal_minutes)::DOUBLE/nullif(sum(ideal_minutes),0) weighted_quality,
      sum(first_pass_ideal_minutes)::DOUBLE/nullif(sum(planned_minutes),0) oee
      FROM analytics.resource_shift GROUP BY ALL""")
    p=json.loads((out/"production/validation.json").read_text())["metrics"]
    f=json.loads((out/"finance/finance_validation.json").read_text())["ledger"]
    checks={}
    def eq(name,actual,expected): checks[name]={"passed":actual==expected,"actual":actual,"expected":expected}
    def scalar(q):return con.execute(q).fetchone()[0]
    def total(name):return int(scalar(f"SELECT sum({name}) FROM annual.monthly_plant"))
    eq("monthly_rows",scalar("SELECT count(*) FROM annual.monthly_plant"),12)
    eq("station_month_grain",scalar("SELECT count(*) FROM annual.monthly_station"),84)
    for name in ("planned_units","started_units","released_units","scrapped_units","shipped_units"):
        eq(name,total(name),p[name])
    for name in ("revenue_cents","cogs_cents","scrap_loss_cents","loaded_payroll_cents","period_payroll_cents","fixed_overhead_cents","unallocated_fixed_cents","gross_margin_cents","modeled_plant_operating_surplus_cents"):
        eq(name,total(name),f[name])
    eq("closing_wip",int(scalar("SELECT ending_wip_units FROM annual.monthly_plant ORDER BY report_month DESC LIMIT 1")),p["ending_wip_units"])
    eq("closing_fg",int(scalar("SELECT ending_fg_units FROM annual.monthly_plant ORDER BY report_month DESC LIMIT 1")),p["ending_finished_goods_units"])
    eq("monthly_station_planned",int(scalar("SELECT sum(planned_minutes) FROM annual.monthly_station")),int(scalar("SELECT sum(planned_minutes) FROM analytics.resource_shift")))
    eq("monthly_station_run",int(scalar("SELECT sum(run_minutes) FROM annual.monthly_station")),int(scalar("SELECT sum(run_minutes) FROM analytics.resource_shift")))
    result={"passed":all(v["passed"] for v in checks.values()),"checks":checks,"source_type":"synthetic",
     "monthly":json.loads(scalar("SELECT to_json(list(t)) FROM (SELECT * FROM annual.monthly_plant ORDER BY report_month) t"))}
    for name in ("monthly_plant","monthly_station"):
        p=str((out/f"{name}.parquet").resolve()).replace("'","''")
        con.execute(f"COPY (SELECT * FROM annual.{name} ORDER BY ALL) TO '{p}' (FORMAT PARQUET,COMPRESSION ZSTD)")
    con.close()
    (out/"monthly_validation.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(json.dumps(result,indent=2,sort_keys=True),flush=True)
    if not result["passed"]:raise SystemExit(1)
