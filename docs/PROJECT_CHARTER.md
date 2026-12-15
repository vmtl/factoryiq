# FactoryIQ — project charter
Status: proposed design baseline, 2026-12-14. Owner: Eric Williams.
Branding decision 2026-12-15: Mack-Arthur Turbo Systems, a division of Williams Performance; facility Mack-Arthur Plant 01 (WP-PLT-01). FactoryIQ remains the analytics platform.

## Business
Williams Performance (Ghost Warehouse supplier SUP-003) is a fictional performance parts manufacturer. FactoryIQ models a proposed turbocharger manufacturing facility as a separate portfolio project. Ghost Warehouse is a prospective downstream customer. Existing supplier master assumptions: 10-day lead time, 98% on-time delivery target, USD 2,000 minimum order. These are synthetic targets, not observed results.

## Operating model
Start with one facility, two shifts and three product families: single-scroll turbo, twin-scroll turbo, and replacement center housing rotating assembly (CHRA). Exact variants, capacity and sourcing remain design assumptions. Buy cast housings, wheels, bearings and fasteners; model precision finishing, inspection, assembly, balancing, final test, packaging and dispatch. Separate raw materials, work in progress, quarantine and finished goods. Track lots, serials, work orders, machine states, shift staffing, scrap and rework. Do not claim actual engineering fitment or safety certification.

## Integration boundary
Ghost Warehouse catalog generator does not explicitly include turbochargers. Use a separate proposed SKU extension with stable FactoryIQ IDs and nullable Ghost Warehouse SKU mappings. Do not overwrite existing catalog records, alter Neon, or claim historical turbocharger transactions. Confirm mapping and purchase order/receipt contract before integration. Source: https://github.com/vmtl/ghost-warehouse/blob/b2b82f0645067fec9754c2e5226b96305949ad3e/data/suppliers.csv and scripts/generate_products.py at the same commit.

## Architecture
Python seeded simulation; immutable Parquet event partitions; DuckDB analytical database; dbt transformations and tests; GitHub Actions for reproducible validation. No hosted database required. BI and web presentation follow validated data. Synthetic records and public empirical research must remain distinguishable.

## Roadmap and acceptance gates
1. Business design: confirm product families, make/buy scope, shifts, customers and assumptions.
2. Manufacturing design: define routing, equipment, capacity, material requirements and quality dispositions.
3. Data contract: define grains, keys, units, timestamps and integration mapping.
4. Pilot simulation: one month of deterministic events; reconcile material, WIP, finished goods and shipments.
5. Engineering: Parquet/DuckDB/dbt, reproducibility, CI, data lineage and validation.
6. Analytics: OEE with documented denominators, yield, scrap, downtime, costs and forecasting. Predictive maintenance requires leakage-safe temporal validation and explicit synthetic limitations.
7. BI: interactive dashboard and optionally Tableau; verify rendered outputs before publication.
8. Supply chain experiment: compare matched baseline and disruption scenarios in an isolated replay; do not alter existing Ghost Warehouse production.
9. Portfolio publication: case study, evidence, limitations, screenshots and employer demo.

No manufacturing observations have been generated at this checkpoint. No production deployment authorized or needed for this design phase.
