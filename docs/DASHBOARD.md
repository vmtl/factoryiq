# FactoryIQ interactive manufacturing intelligence
## Purpose and architecture
An employer-facing, offline interactive reporting dashboard. Single self-contained HTML file, generated with Python and DuckDB from the pinned, validated artifacts. CSS and JavaScript are embedded along with the compact reporting data; no CDN, credentials, external API, database connection at view time or live data. The original warehouse is opened read-only; export checks reconcile report totals, verify source lineage and preserve separate experiment scopes. CSV downloads export the current view's primary displayed source rows: monthly plant overview, station/month production scope, selected service cohorts, selected financial month, selected planning study/policy, reliability scenario, or source listing. Data model and visual code are tracked, not a static hand-entered screen.

## Interactive reporting views
- Overview: annual production, dispatch fill, matured line delivery OTIF, revenue, monthly trend, annual station OEE.
- Production and quality: period and station filtering, ratios from summed minutes, daily/monthly production, full-year SKU quality table explicitly independent of filters.
- Customer service: due-month, SKU, customer filtering; include January 2026 not-yet-mature orders in cohort visibility but exclude them from OTIF. When a cohort denominator is zero show undefined OTIF.
- Financial: month filter, dispatch revenue and COGS, bridge from gross margin to modeled plant operating surplus; annual SKU margin table separately labeled.
- Planning: distinct tabs for annual service counterfactual, weekly held-out forecast, and weekly constrained replay; SKU/policy and illustrative backlog penalty controls; do not conflate delivery OTIF with same-week unit dispatch.
- Reliability: independent synthetic telemetry scenarios, held-out model and alert-policy metrics; no field validation or deployed predictive model.
- Data and methodology: validation evidence, source links, SHA-256 and aggregate grain.

The final [automated dashboard build](https://github.com/vmtl/factoryiq/actions/runs/49638487777) passed 12 data-integrity checks and 28 Chromium browser checks and confirmed the committed standalone demo is byte-identical to the generated build. Equipment OEE bars use no arbitrary performance thresholds. UI tests open the generated HTML in Chromium, check known KPIs, switch views, change filters, download the filtered finance CSV, detect JavaScript errors and check mobile and desktop document overflow. Screenshots accompany the artifact. The data is entirely synthetic and generated; this is not a real factory or a full-company P&L. The frontend is an offline static BI application, not a hosted database or deployment.

## Reproduce
Extract the pinned artifacts into build/dashboard-sources directories as specified in .github/workflows/dashboard.yml, then:
```sh
pip install -r requirements.txt playwright==1.51.0
python -m playwright install chromium
python dashboard/export.py --warehouse build/dashboard-sources/warehouse --service build/dashboard-sources/service --forecast build/dashboard-sources/forecast --inventory build/dashboard-sources/inventory --reliability build/dashboard-sources/reliability --out build/dashboard
python dashboard/test_browser.py --dashboard build/dashboard
```
Open build/dashboard/index.html in a standard desktop browser, or download the generated [standalone dashboard](../demo/index.html) (use GitHub's Download raw file button). The full-data JSON and rendered screenshots are included. No Ghost Warehouse modification and no public hosting configured yet; artifact availability follows GitHub Actions retention; the versioned demo HTML is retained in the repository. Pinned input artifacts must be available to rebuild the export, so rerun their source workflows and update pins if they expire. A future static deployment can use the same tested HTML.

## Interview demo
Start with an executive business question: why are high dispatch fill and weak OTIF simultaneously possible? Use the customer service filters, explain due-date cohorts and denominator choice. Move to operations and show how station OEE is derived from sums of minute measures; then use finance and planning to discuss service, inventory and costs. Point to the data and methodology view for tests and provenance. Change a filter and download the rows, reproduce one aggregation in SQL. Demonstrate the code, not just the frontend; distinguish AI-assisted implementation and your personally executed work.
