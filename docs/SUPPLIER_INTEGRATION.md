# FactoryIQ × Ghost Warehouse — supplier exchange and transport-disruption study

## Scope
Ghost Warehouse's pinned supplier master identifies SUP-003 Williams Performance (10 calendar-day lead time, 98% delivery target, $2,000 minimum order, USD). Its pinned catalog generator produces 2,500 products and does not list turbochargers or CHRAs. This study adds a **proposed** extension mapping for six FactoryIQ products (GW-X-WP-*), without editing the historical product catalog, prior transactions, application, or Neon database. The original supplier CSV and catalog generator are pinned at Ghost Warehouse commit b2b82f0645067fec9754c2e5226b96305949ad3e and their Git blob hashes are verified. They are copied as reference inputs, not altered. FactoryIQ's baseline had no CUS-GW orders.

## Matched alternative world
The source is the validated FactoryIQ annual warehouse (run 49632249877), opened read-only and checked byte-for-byte unchanged. Reserve every fifth packed serial within SKU (20% rounded down), sorted by release timestamp and serial; the reserved serials are a hypothetical reassignment of actual synthetic releases, not incremental builds or shipments. The rest of factory output is not modeled in this replay. Each Monday, generate one six-line PO (70 units total: 16/16/12/12/7/7 by SKU) due ten calendar days later. Include orders due by December 31, 2025. Use the existing synthetic manufacturer selling price as the proposed warehouse purchase price in integer USD cents. No fitment claim or real contract. Use FIFO available reserved units to satisfy open POs starting two days before the due date, with partial ASN batches. In both conditions, warehouse customer demand is modeled as the same fixed quantity per SKU on the PO due day, independent of measured releases. No demand forecast claim.

The normal arm has two calendar-day transit. For the disrupted arm, add five calendar days to dispatches dated April 1–30. Both arms retain exactly the same PO lines, source serial allocation, dispatches and downstream demand. Receipts accept the entire ASN when it arrives within the horizon; after-horizon shipments remain explicitly in transit. Warehouse begins with zero on-hand stock/backlog, serves old backlog first and then current demand. No inventory reservation feedback, receiving labor/capacity, substitution, quality rejection, returns, freight, cost of delay or holidays. This is a date-grain, single deterministic experiment; not a full Ghost Warehouse simulation or causal claim about a real supplier.

## Exchange tables (scenario is a mandatory key on scenario facts)
- sku_extension: one proposed SKU per factory SKU (UOM EA).
- purchase_order_lines: one PO / line, immutable shared order book; includes supplier, proposed SKU, ordered quantity, purchase price cents, order/due dates.
- reserved_serials: one original source serial with factory SKU, exact source release timestamp and local release date.
- shipment_lines: scenario + ASN ID; includes PO/line foreign key, dispatch/scheduled receipt, quantity, SKU, purchase price.
- shipment_serials: scenario + ASN + serial; one shipment per serial per arm.
- receipt_lines: scenario + GRN; ASN and PO/line, accepted/rejected quantity, receipt date and price.
- supplier_scorecard: scenario + PO/line; dispatched, received, on-time received, open and in-transit; OTIF is full line accepted by due date. No immature PO due dates at cutoff.
- daily_ledger: scenario + local date + factory SKU; five stock states and daily flows.
- monthly_metrics: scenario + calendar month + factory SKU; flow sums, due-line OTIF numerator/denominator, and end-of-month stocks. Backlog unit-days sum each day's end backlog, not unique unserved units.
- scenario_summary: one row per replay arm, including received procurement value and close inventory value; not company revenue or realized profit.

Validator checks supplier source pin, source counts and SKU/serial parity, purchase minimums, keys, chronology, stock equation at each date, PO line reconciliation, matched arms, actual difference in transit, monthly totals, and independent SQL receipt/serial identity. CSVs, DuckDB and JSON are included in the workflow artifact. All data synthetic.

## Reproduce
Extract annual warehouse artifact to build/supplier-source. Run:
```sh
pip install -r requirements.txt playwright==1.51.0
python -m unittest discover -s integration -p 'test_replay.py' -v
python integration/replay.py --warehouse build/supplier-source --out build/supplier
python integration/publish.py --report build/supplier/report.json --out build/supplier/web
python integration/test_web.py --site build/supplier/web
```
The replay writes a new database only. Open build/supplier/web/index.html offline. Pinned workflow artifacts expire; the source warehouse can be regenerated from its documented inputs. 

## Interview walkthrough
Start with why the integration is isolated: historical Ghost Warehouse had no turbo SKUs. Explain business keys (SUP-003, proposed SKU, PO line, ASN, serial and GRN), then demonstrate how a matched transit shock affects downstream service while total dispatched units remain identical. Demonstrate an anti-join for orphan serials, and calculate OTIF without double-counting partial ASNs.

```sql
-- PO line is the denominator, not ASN or serial count.
select scenario, count(*) AS due_po_lines, sum(otif) AS otif_lines,
       round(100.0*sum(otif)/nullif(count(*),0),2) AS otif_pct
from supplier_scorecard group by scenario;

-- Receipt-to-ASN lineage (include scenario in joins).
select r.scenario,r.receipt_id,r.po_id,r.po_line,r.receipt_date,
       r.accepted_qty,s.dispatch_date,s.shipped_qty
from receipt_lines r join shipment_lines s
on r.scenario=s.scenario and r.shipment_id=s.shipment_id
where r.receipt_id like 'GRN-%' order by r.scenario,r.receipt_id limit 10;
```
Explain why a backlog unit-day is exposure, not monetary loss. Personally run the SQL and verify a receipt chain before presenting this as a demonstrated skill. State that AI assisted implementation and that the experiment uses a fictional warehouse and factory.
