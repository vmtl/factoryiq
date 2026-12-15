# FactoryIQ — employer review case study

Eric Williams · Data Analytics & Engineering Portfolio · AI-assisted synthetic project.

[Open the production portfolio](https://factoryiq-opal.vercel.app/) · [Source](https://github.com/vmtl/factoryiq) · [Technical walkthrough](INTERVIEW_WALKTHROUGH.md)

## Business situation
A fictional performance-parts manufacturer needs to understand output, cost, quality, service levels and delivery risk before selling turbochargers to a downstream distributor. The project builds on Eric's actual operations reporting and automation experience at Amazon, but does not represent Amazon data or employer results.

## Architecture and evidence
Python simulations generate traceable operational events; Parquet and DuckDB preserve replay artifacts; dbt produces a warehouse with explicit fact grains, reconciliation and data tests. A static interactive BI application displays computed reports rather than manually entered statistics. An isolated contract maps six proposed products to existing Ghost Warehouse supplier SUP-003, with purchase-order, ASN, serial and receipt records. GitHub Actions validates exports and browser behavior. The exact tested HTML was published to Vercel.

| Area | Evidence |
|---|---|
| Engineering | Annual warehouse: 1,402,713 mixed-grain bronze rows, 48 dbt models, 154 dbt tests, 49 cross-layer checks ([run](https://github.com/vmtl/factoryiq/actions/runs/49632249877)). |
| Manufacturing | 20,880 starts, 20,577 releases and shipments, 303 scrap. Dispatch fill 98.01%; matured-line delivery OTIF 26.61%. Distinct unit/line denominators. |
| Planning | Held-out forecast selected a fixed plan reference at 5.41% WAPE; the synthetic generator favors that plan, so it is not a general model-ranking claim. Inventory experiment separately compares service and stock. |
| Reliability | Held-out synthetic episode-based alert evaluation with an age-only comparator and a negative control. Sensor models did not consistently improve over the simpler comparator; no deployed predictive model. |
| Supply chain | 50 POs, 300 due lines, 3,500 units shipped in each matched arm. April transit delay reduces simulated line OTIF 100% to 90%, same-day downstream demand fill 100% to 90%, and increases backlog exposure 0 to 1,750 unit-days; year-end backlog zero in both. 33 gates and 12 browser checks ([run](https://github.com/vmtl/factoryiq/actions/runs/49641073920)). |

Results are synthetic and arise from separate experiments; they are neither additive nor actual improvements. The normal supplier arm is idealized (zero opening warehouse stock, enough reserved serials, scheduled matched demand); no actual financial savings or validated real-world forecast quality.

## Interview strategy: two-minute walkthrough
1. Define the decision: high completion totals can hide poor customer delivery service.
2. Show the manufacturing overview; explain why shipped units / ordered units is different from on-time lines / matured lines.
3. Pick a customer or station filter and explain the report grain; point to data lineage and test evidence.
4. Switch to supplier integration. Explain the versioned proposed mapping and PO/ASN/GRN keys, the matched transport perturbation, and how late supply accumulates backlog exposure.
5. Close with what to improve next: realistic demand, safety stock, receiving constraints, multiple seeds and external calibration. Avoid presenting any simulated result as an employer result.

## Suggested résumé language — adapt after personally reproducing and understanding
- Designed an AI-assisted automotive manufacturing and supply-chain analytics portfolio using Python, DuckDB, Parquet, dbt, SQL and GitHub Actions, modeling 1.4M synthetic mixed-grain records with 48 transformation models and automated data-quality checks.
- Developed a simulated supplier exchange joining orders, shipments, serial-level inventory and receipts; evaluated matched delivery-delay scenarios with line-level OTIF, downstream fulfillment and backlog exposure; published an interactive static BI demonstration.
- Evaluated synthetic demand forecasting and predictive-maintenance model alternatives with chronological validation, simple baselines and negative controls; documented limitations and avoided overstating model benefit.

Use the wording only to the extent you can explain and substantiate the work. AI assisted design implementation, development and test execution. Distinguish personal contributions, questions, review, and exercises from work generated or executed by the assistant.
