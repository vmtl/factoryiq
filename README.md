# FactoryIQ | Mack-Arthur Turbo Systems
Manufacturing intelligence and data engineering platform for automotive turbocharger production.

FactoryIQ models Mack-Arthur Turbo Systems, the fictional manufacturing division of Williams Performance (Ghost Warehouse supplier SUP-003). The proposed plant will produce aftermarket turbochargers and replacement CHRAs. All operational data will be synthetic; no BMW affiliation, verified fitment or real-world performance claims.

**Status:** design baseline v0.2.0; no simulated transactions or deployed analytics yet.

- [Project charter and roadmap](docs/PROJECT_CHARTER.md)
- [Operating model and capacity assumptions](docs/OPERATING_MODEL.md)
- [Logical data contract](docs/DATA_CONTRACT.md)
- [Machine-readable factory configuration](config/factory_design.json)

- [Manufacturing master data and costing](docs/MASTER_DATA.md)
- [Master data configuration](config/master_data.json)
- [DuckDB schema](sql/001_schema.sql)

Planned stack: Python, Parquet, DuckDB, dbt and GitHub Actions. Ghost Warehouse remains independent; future integration uses an isolated, versioned data contract, not a production database modification.
