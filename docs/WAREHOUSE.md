# FactoryIQ warehouse v0.7 — validated batch baseline

## Architecture
- Bronze: 27 original typed Parquet tables from validated manufacturing pilot run 49553803965 and four serial/payroll/overhead accounting tables from validated finance run 49569282706. Ingestion verifies source report status, matching run manifest, original Parquet row parity against the finance DB, and records hashes. No source mutation. One local DuckDB file holds three schemas.
- Silver: 31 explicitly named dbt staging models, preserving source types and grain; no silent cleansing, imputation or deduplication. Composite key, null, synthetic provenance and cross-relation tests fail the build. Intermediate resource-shift calculation is also materialized in silver.
- Gold: nine existing manufacturing reporting outputs rebuilt as dbt ref dependencies, three independently derived financial reports, and a new production-attempt fact enriched with product, routing and shift dimensions. Ratios and money use existing validated metric definitions. No average of percentages. Exact multiset parity checks against prior validated outputs, excluding the new fact (tested for coverage). Gold exports are Parquet.
- Lineage: source/ref dependency graph in dbt manifest and generated docs catalog. CI records build result, source manifest and resolved Python packages. No credentials, Neon or deployment. Baseline artifact expires; after expiry regenerate and verify pinned inputs before repointing.

## Scope and usage
This is a local batch medallion-style warehouse, not a cloud lakehouse or incremental production ingestion. No ML telemetry ingestion yet: the separate reliability experiment must retain distinct scenario provenance. No historical Ghost Warehouse linkage. Version-pinned dbt Core 1.9.8, dbt-duckdb 1.9.6 and DuckDB 1.4.3 are deliberately used for compatibility with prior source snapshots, not claimed as latest versions. Run from repository root after downloading the two validated artifacts:
```sh
pip install -r warehouse/requirements.txt
python warehouse/ingest.py --pilot build/pilot-source --finance build/finance-source --out build/warehouse
export FACTORYIQ_DBT_PATH="$PWD/build/warehouse/factoryiq.duckdb"
dbt build --project-dir warehouse --profiles-dir warehouse
dbt docs generate --project-dir warehouse --profiles-dir warehouse
python warehouse/verify.py --out build/warehouse --finance build/finance-source
```

## Executed evidence — December 15, 2026
[Successful run 49603465262](https://github.com/vmtl/factoryiq/actions/runs/49603465262), commit 030284b185ee2afc805d099fba65e958bf6bfe99, artifact 16910717298. 31 bronze tables, 123,647 bronze rows (includes multiple fact grains and finance derivatives, not unique events), 45 dbt table models (32 silver and 13 gold), 150/150 dbt data tests, 44/44 cross-layer checks. The 12 pre-existing gold reports exactly match their validated references as row multisets; the new operation fact contains 12,269 rows with tested coverage. Catalog and manifest generated. Initial run built all models and passed all dbt tests but final cross-database reference-view evaluation failed; fixed by evaluating reference views in their original read-only database connection, then comparing Parquet snapshots. No source or metric changes. The artifact includes DuckDB, gold Parquet, lineage documentation, resolved dependencies and validation reports. Separate telemetry experiment not ingested yet. No cloud warehouse, production deployment or changes to Ghost Warehouse.

## Annual extension and December regression
The original validated checkpoint above remains historically accurate. Subsequent [annual validation](https://github.com/vmtl/factoryiq/actions/runs/49632249877) uses the same source grains and three new monthly marts. [December regression](https://github.com/vmtl/factoryiq/actions/runs/49632249516) passed 48 models, 154 dbt tests and 44 cross-layer checks following the extension. See docs/ANNUAL_WAREHOUSE.md for annual scope, metrics and the explicit-zero balance fix.
