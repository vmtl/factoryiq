# FactoryIQ warehouse v0.7 — implementation candidate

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
