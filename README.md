# FactoryIQ
Manufacturing intelligence and data engineering platform for automotive turbocharger production.

FactoryIQ models Williams Performance, a fictional supplier in the Ghost Warehouse ecosystem. The proposed plant will produce aftermarket turbochargers and replacement CHRAs. All operational data will be synthetic; no BMW affiliation, verified fitment or real-world performance claims.

**Status:** design baseline v0.1.0; no simulated transactions or deployed analytics yet.

- [Project charter and roadmap](docs/PROJECT_CHARTER.md)
- [Operating model and capacity assumptions](docs/OPERATING_MODEL.md)
- [Logical data contract](docs/DATA_CONTRACT.md)
- [Machine-readable factory configuration](config/factory_design.json)

Planned stack: Python, Parquet, DuckDB, dbt and GitHub Actions. Ghost Warehouse remains independent; future integration uses an isolated, versioned data contract, not a production database modification.
