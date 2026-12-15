# Annual warehouse and BI reporting contract — validated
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

## Executed evidence — December 15, 2026
[Annual success run 49632249877](https://github.com/vmtl/factoryiq/actions/runs/49632249877), commit 1f6c041d1066302e8fc34855fce79bee8daf33e4, artifact 16924615592. 31 bronze tables and 1,402,713 bronze rows (mixed grains, including finance derivatives; not unique events); 48 dbt models (32 silver, 16 gold), 154 dbt tests, 49 cross-layer checks all passed. 14 gold reports match prior validated reference reports exactly as row multisets, including both monthly marts. 365 calendar days, 12 plant months, 84 station/month rows, 13 due-month cohorts (including future due dates), 139,291 operation attempts and 1,566 order lines. The [December regression run 49632249516](https://github.com/vmtl/factoryiq/actions/runs/49632249516), same commit, artifact 16924221506, also passed 48 models, 154 dbt tests and 44 cross-layer checks. Both builds generated dbt catalog and manifest; artifacts expire January 14, 2027.

Initial annual attempt 49632019413 passed all 153 then-existing dbt tests, but exact reference parity caught two absent plant statement metrics when annual ending WIP and finished goods were zero. SQL filtered sums return NULL for empty groups; UNPIVOT dropped those metrics. Corrected the four disposition sums with COALESCE(...,0) and added a test requiring 18 distinct nonnull ledger metrics per run. Reference parity remains unchanged. This is a reporting bug fix, not a change to factory simulation assumptions. No deployment.
