# FactoryIQ | Mack-Arthur Turbo Systems
Manufacturing intelligence and data engineering platform for automotive turbocharger production.

**[Live FactoryIQ portfolio](https://factoryiq-opal.vercel.app/)** · [Manufacturing dashboard](https://factoryiq-opal.vercel.app/manufacturing.html) · [Supplier integration](https://factoryiq-opal.vercel.app/supply-chain.html) · [Employer case study](docs/EMPLOYER_CASE_STUDY.md)

FactoryIQ models Mack-Arthur Turbo Systems, the fictional manufacturing division of Williams Performance (Ghost Warehouse supplier SUP-003). The proposed plant will produce aftermarket turbochargers and replacement CHRAs. All operational data will be synthetic; no BMW affiliation, verified fitment or real-world performance claims.

**Status:** December 2025 baseline pilot validated; SQL manufacturing analytics validated (31 checks); management accounting validated (28 checks); predictive maintenance experiment executed (40 checks across data and model stages). dbt warehouse validated (45 models, 150 dbt tests and 44 cross-layer checks). Full-year manufacturing history validated; fixed-order production planning experiment validated; annual dbt warehouse validated (48 models, 154 dbt tests, 49 cross-layer checks). Weekly demand forecasting and availability-target study validated (6 unit tests, 19 study checks). Constrained weekly inventory planning study validated (6 unit tests, 18 study checks). Interactive dashboard validated (12 export integrity checks, 28 browser checks); offline demo available. Isolated Ghost Warehouse supplier exchange validated (4 unit tests, 33 reconciliation checks, 12 browser checks); static portfolio build verified and deployed publicly to Vercel.

- [Project charter and roadmap](docs/PROJECT_CHARTER.md)
- [Operating model and capacity assumptions](docs/OPERATING_MODEL.md)
- [Logical data contract](docs/DATA_CONTRACT.md)
- [Machine-readable factory configuration](config/factory_design.json)

- [Manufacturing master data and costing](docs/MASTER_DATA.md)
- [Master data configuration](config/master_data.json)
- [DuckDB schema](sql/001_schema.sql)

- [Verified manufacturing pilot](https://github.com/vmtl/factoryiq/actions/runs/49553803965)
- [Pilot methodology](docs/PILOT.md)
- [Manufacturing KPI methodology](docs/ANALYTICS.md)

- [Verified manufacturing analytics](https://github.com/vmtl/factoryiq/actions/runs/49568030199)
- [Management cost accounting methodology](docs/FINANCE.md)

- [Verified manufacturing finance](https://github.com/vmtl/factoryiq/actions/runs/49569282706)
- [Predictive maintenance research design](docs/PREDICTIVE_MAINTENANCE.md)

- [Validated predictive maintenance experiment](https://github.com/vmtl/factoryiq/actions/runs/49601609161)
- [Reliability experiment methodology and results](docs/RELIABILITY_EXPERIMENT.md)

- [dbt warehouse architecture](docs/WAREHOUSE.md)
- [Predictive maintenance interview practice](docs/INTERVIEW_ML.md)

- [Validated dbt warehouse and lineage artifacts](https://github.com/vmtl/factoryiq/actions/runs/49603465262)

- [Annual manufacturing history](docs/ANNUAL.md)
- [Interview walkthrough and practice](docs/INTERVIEW_WALKTHROUGH.md)

- [Validated annual manufacturing history](https://github.com/vmtl/factoryiq/actions/runs/49606411563)
- [Production planning experiment](docs/SERVICE_EXPERIMENT.md)
- [Validated planning comparison](https://github.com/vmtl/factoryiq/actions/runs/49609608236)
- [Annual warehouse and BI reporting contract](docs/ANNUAL_WAREHOUSE.md)
- [Validated annual dbt warehouse](https://github.com/vmtl/factoryiq/actions/runs/49632249877)
- [Demand forecasting and planning study](docs/DEMAND_FORECAST.md)
- [Validated weekly forecast backtest and target sensitivity](https://github.com/vmtl/factoryiq/actions/runs/49634163554)
- [Constrained inventory planning study](docs/INVENTORY_STUDY.md)
- [Validated inventory policy comparison](https://github.com/vmtl/factoryiq/actions/runs/49636008680)
- [Interactive dashboard and metric contract](docs/DASHBOARD.md)
- [Ghost Warehouse supplier integration methodology and results](docs/SUPPLIER_INTEGRATION.md)
- [Validated supplier integration and portfolio bundle](https://github.com/vmtl/factoryiq/actions/runs/49641073920)
- [Production release record](docs/PUBLICATION.md)
- [Static portfolio entrypoint](public-demo/index.html) (download all three HTML files to the same folder for offline navigation)
- [Download standalone dashboard](demo/index.html) (use GitHub's Download raw file button)
- [Validated dashboard build and downloadable bundle](https://github.com/vmtl/factoryiq/actions/runs/49638487777)

Stack: Python, Parquet, DuckDB, dbt and GitHub Actions. Ghost Warehouse remains independent; the isolated supplier replay uses a versioned proposed SKU extension and read-only snapshots, not a production database modification.
