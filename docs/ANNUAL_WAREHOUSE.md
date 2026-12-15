# Annual warehouse and BI reporting contract — implementation pending CI
Build a separate annual DuckDB warehouse from the validated annual workflow 49606411563. The original December workflow continues to use its own pinned artifacts and separate database. Same bronze/silver source grains and existing gold definitions, no duplicate history. Both refresh paths build three additional gold marts:

| Mart | Grain | Key analytical rule |
|---|---|---|
| mart_monthly_plant | run, scenario, local calendar month | Sum monthly flows, use last-day balance, dispatch revenue and COGS in integer cents |
| mart_monthly_station | run, scenario, calendar month, station | Ratio of summed minutes; never average OEE |
| mart_due_month_service | run, scenario, due calendar month | Count matured lines and on-time-in-full lines; keep unmatured orders visible and exclude from denominator |

The legacy mart_station_month is a whole-run station rollup, not a monthly series. Do not use it for month-by-month charts. Separate the service planning counterfactual artifact from observed baseline fact tables. The due-month mart may include due dates outside the simulation horizon, because an order can be due after year end; it is not a dispatch-period series.

New tests reconcile monthly totals and closing balances to daily production, check mart key uniqueness, and reconcile due-month totals to order-line details. For annual source only, verify two monthly marts match prior annual tables exactly as row multisets and assert 12 plant months, 84 station/month rows and 365 calendar days. All original warehouse tests and parity comparisons still run. Artifact includes gold Parquet, DuckDB, manifest, catalog and verification report. No external deployment. No Ghost Warehouse data or changes.

Run with source artifact extracted to build/annual-source:
```sh
pip install -r warehouse/requirements.txt
python warehouse/ingest.py --pilot build/annual-source/production --finance build/annual-source/finance --annual-root build/annual-source --out build/annual-warehouse
export FACTORYIQ_DBT_PATH="$PWD/build/annual-warehouse/factoryiq.duckdb"
dbt build --project-dir warehouse --profiles-dir warehouse
dbt docs generate --project-dir warehouse --profiles-dir warehouse
python warehouse/verify.py --out build/annual-warehouse --finance build/annual-source/finance
```
