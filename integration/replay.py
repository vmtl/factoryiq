"""Isolated, date-grain SUP-003 supply-chain replay; no operational writes."""
import argparse, csv, hashlib, json
from collections import defaultdict, deque
from datetime import date, timedelta
from pathlib import Path
from ghost_catalog_source import generate

ROOT = Path(__file__).resolve().parent
START, END = date(2025,1,1), date(2025,12,31)
SOURCE_RUN = 49632249877
GHOST_COMMIT = "b2b82f0645067fec9754c2e5226b96305949ad3e"
SUPPLIER = "SUP-003"
SCENARIOS = {"normal": 0, "april_delay": 5}
PLAN = {"WP-TC-SS-01":16,"WP-TC-SS-02":16,"WP-TC-TS-01":12,"WP-TC-TS-02":12,"WP-CH-01":7,"WP-CH-02":7}

def days(start=START,end=END):
    return (start + timedelta(days=i) for i in range((end-start).days+1))

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def git_blob(path):
    b=path.read_bytes();return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()

def contract():
    assert git_blob(ROOT/"ghost_suppliers.csv")=="c8fa09c12f808c5c2876e4fb98d86f88fcf43be7"
    assert git_blob(ROOT/"ghost_catalog_source.py")=="fbbe7e9f7b6529bd8a3f9d8d15e5f67f2b893ce2"
    with (ROOT/"ghost_suppliers.csv").open(newline="") as f:
        suppliers=list(csv.DictReader(f))
    s=[x for x in suppliers if x["supplier_id"]==SUPPLIER]
    assert len(s)==1 and s[0]["supplier_name"]=="Williams Performance" and s[0]["lead_time_days"]=="10" and s[0]["minimum_order_usd"]=="2000" and s[0]["on_time_delivery_target_pct"]=="98" and s[0]["currency"]=="USD" and s[0]["simulated"]=="true"
    original=generate()
    assert len(original)==2500 and not any("turbocharger" in x[1].lower() or "chra" in x[1].lower() for x in original)
    design=json.loads((ROOT.parent/"config/factory_design.json").read_text())
    master=json.loads((ROOT.parent/"config/master_data.json").read_text())
    prices={x["sku"]:x["unit_price_cents"] for x in master["cost_model"]["price_list"]}
    mapping=[]
    for p in design["products"]:
        sku=p["sku"];assert p["ghost_sku"] is None and sku in PLAN
        mapping.append(dict(factory_sku=sku,proposed_ghost_sku="GW-X-"+sku,supplier_code=SUPPLIER,
                            family=p["family"],variant=p["variant"],uom="EA",purchase_price_cents=prices[sku],status="proposed_extension",source_type="synthetic"))
    assert len(mapping)==len(PLAN)==len({p["proposed_ghost_sku"] for p in mapping}) and not ({p["proposed_ghost_sku"] for p in mapping}&{x[0] for x in original})
    return s[0],mapping

def make_orders(mapping):
    prices={p["factory_sku"]:p["purchase_price_cents"] for p in mapping}
    result=[]
    for d in days():
        if d.weekday()!=0 or d+timedelta(days=10)>END: continue
        for i,sku in enumerate(PLAN,1):
            result.append(dict(po_id="GW-PO-"+str(d),po_line=i,factory_sku=sku,proposed_ghost_sku="GW-X-"+sku,
                supplier_code=SUPPLIER,uom="EA",order_date=d,due_date=d+timedelta(days=10),ordered_qty=PLAN[sku],
                purchase_price_cents=prices[sku]))
    return result

def reserve(releases):
    """Every fifth released serial within SKU is reserved in an alternate world."""
    counts=defaultdict(int);selected=[]
    for r in releases:
        counts[r["factory_sku"]]+=1
        if counts[r["factory_sku"]]%5==0:selected.append(r)
    return selected

def replay(name,delay,orders,allocated):
    byday=defaultdict(list)
    for r in allocated:byday[r["release_date"]].append(r)
    factory={sku:deque() for sku in PLAN};stock={s:0 for s in PLAN};backlog={s:0 for s in PLAN}
    waiting={s:deque() for s in PLAN};remaining={(r["po_id"],r["po_line"]):r["ordered_qty"] for r in orders}
    neworders=defaultdict(list);demand=defaultdict(int)
    for p in orders:
        neworders[p["order_date"]].append(p);demand[p["due_date"],p["factory_sku"]]+=p["ordered_qty"]
    in_transit=defaultdict(list);shipment=[];serials=[];receipts=[];daily=[];outstanding={s:0 for s in PLAN};pipe={s:0 for s in PLAN}
    for d in days():
        inflow=defaultdict(int);placed=defaultdict(int);sent=defaultdict(int);received=defaultdict(int)
        for r in byday[d]:factory[r["factory_sku"]].append(r);inflow[r["factory_sku"]]+=1
        for p in neworders[d]:
            sku=p["factory_sku"];waiting[sku].append(p);outstanding[sku]+=p["ordered_qty"];placed[sku]+=p["ordered_qty"]
        for sku in PLAN:
            while waiting[sku] and factory[sku]:
                p=waiting[sku][0];key=p["po_id"],p["po_line"]
                if d<p["due_date"]-timedelta(days=2):break
                q=min(remaining[key],len(factory[sku]));sid=f"ASN-{len(shipment)+1:06d}"
                transit=2+(delay if date(2025,4,1)<=d<=date(2025,4,30) else 0)
                arrival=d+timedelta(days=transit);remaining[key]-=q;sent[sku]+=q;outstanding[sku]-=q;pipe[sku]+=q
                sh=dict(scenario=name,shipment_id=sid,po_id=key[0],po_line=key[1],factory_sku=sku,proposed_ghost_sku=p["proposed_ghost_sku"],supplier_code=SUPPLIER,uom="EA",dispatch_date=d,scheduled_receipt_date=arrival,shipped_qty=q,purchase_price_cents=p["purchase_price_cents"])
                shipment.append(sh);in_transit[arrival].append(sh)
                for _ in range(q):
                    r=factory[sku].popleft();serials.append(dict(scenario=name,shipment_id=sid,factory_sku=sku,serial_id=r["serial_id"],source_release_date=r["release_date"]))
                if remaining[key]==0:waiting[sku].popleft()
        for sh in in_transit[d]:
            sku=sh["factory_sku"];q=sh["shipped_qty"];received[sku]+=q;stock[sku]+=q;pipe[sku]-=q
            receipts.append(dict(scenario=name,receipt_id="GRN-"+sh["shipment_id"],shipment_id=sh["shipment_id"],po_id=sh["po_id"],po_line=sh["po_line"],factory_sku=sku,proposed_ghost_sku=sh["proposed_ghost_sku"],supplier_code=SUPPLIER,uom="EA",receipt_date=d,accepted_qty=q,rejected_qty=0,purchase_price_cents=sh["purchase_price_cents"]))
        for sku in PLAN:
            dem=demand[d,sku];opening_stock=stock[sku]-received[sku];opening_backlog=backlog[sku]
            # Existing backlog consumes receipts first; only remainder fills today's new demand.
            old_fill=min(stock[sku],backlog[sku]);stock[sku]-=old_fill;backlog[sku]-=old_fill
            same_day=min(stock[sku],dem);stock[sku]-=same_day;backlog[sku]+=dem-same_day
            daily.append(dict(scenario=name,date=d,factory_sku=sku,reserved_units=inflow[sku],po_ordered=placed[sku],dispatched=sent[sku],received=received[sku],demand=dem,fulfilled=old_fill+same_day,same_day_filled=same_day,closing_factory_stock=len(factory[sku]),closing_open_po=outstanding[sku],closing_in_transit=pipe[sku],opening_warehouse_stock=opening_stock,opening_backlog=opening_backlog,closing_warehouse_stock=stock[sku],closing_backlog=backlog[sku]))
    return shipment,serials,receipts,daily

def scope_summary(name,orders,shipments,receipts,daily):
    arrivals=defaultdict(int);allreceived=defaultdict(int);dispatched=defaultdict(int)
    due={(p["po_id"],p["po_line"]):p for p in orders}
    for s in shipments:dispatched[s["po_id"],s["po_line"]]+=s["shipped_qty"]
    for r in receipts:
        k=r["po_id"],r["po_line"];allreceived[k]+=r["accepted_qty"]
        if r["receipt_date"]<=due[k]["due_date"]:arrivals[k]+=r["accepted_qty"]
    lines=[dict(scenario=name,**p,dispatched_qty=dispatched[k],received_qty=allreceived[k],on_time_received_qty=arrivals[k],otif=int(arrivals[k]==p["ordered_qty"]),open_po_qty=p["ordered_qty"]-dispatched[k],in_transit_qty=dispatched[k]-allreceived[k]) for k,p in due.items()]
    total=lambda col:sum(x[col] for x in daily)
    last=[x for x in daily if x["date"]==END]
    price={p["factory_sku"]:p["purchase_price_cents"] for p in orders}
    summary=dict(scenario=name,po_lines=len(lines),otif_lines=sum(r["otif"] for r in lines),po_ordered=total("po_ordered"),dispatched=total("dispatched"),received=total("received"),demand=total("demand"),fulfilled=total("fulfilled"),same_day_filled=total("same_day_filled"),backlog_unit_days=total("closing_backlog"),max_daily_backlog=max(sum(x["closing_backlog"] for x in daily if x["date"]==d) for d in days()),**{k:sum(r[k] for r in last) for k in ["closing_factory_stock","closing_open_po","closing_in_transit","closing_warehouse_stock","closing_backlog"]},received_value_cents=sum(r["accepted_qty"]*r["purchase_price_cents"] for r in receipts),ending_inventory_cents=sum(r["closing_warehouse_stock"]*price[r["factory_sku"]] for r in last))
    summary["otif_pct"]=round(100*summary["otif_lines"]/summary["po_lines"],4);summary["same_day_fill_pct"]=round(100*summary["same_day_filled"]/summary["demand"],4)
    monthly=[]
    for month in range(1,13):
        for sku in PLAN:
            rows=[r for r in daily if r["date"].month==month and r["factory_sku"]==sku]
            ls=[r for r in lines if r["due_date"].month==month and r["factory_sku"]==sku]
            last=rows[-1]
            monthly.append(dict(scenario=name,month=f"2025-{month:02d}",factory_sku=sku,po_lines=len(ls),otif_lines=sum(r["otif"] for r in ls),**{k:sum(r[k] for r in rows) for k in ["po_ordered","dispatched","received","demand","fulfilled","same_day_filled","closing_backlog"] if k!="closing_backlog"},backlog_unit_days=sum(r["closing_backlog"] for r in rows),**{k:last[k] for k in ["closing_factory_stock","closing_open_po","closing_in_transit","closing_warehouse_stock","closing_backlog"]}))
    return summary,lines,monthly

def check_replay(orders,allocated,results):
    checks={}
    def check(k,v):
        checks[k]=bool(v)
        if not v:raise ValueError("Replay validation failed: "+k)
    check("unique_allocated_serials",len({r["serial_id"] for r in allocated})==len(allocated))
    check("po_unique_and_minimum",len({(r["po_id"],r["po_line"]) for r in orders})==len(orders) and all(sum(p["ordered_qty"]*p["purchase_price_cents"] for p in orders if p["po_id"]==k)>=200000 for k in {r["po_id"] for r in orders}))
    allocated_by_id={r["serial_id"]:r for r in allocated};order_by_key={(r["po_id"],r["po_line"]):r for r in orders}
    for name,(sh,ss,grn,ds,summary,lines,months) in results.items():
        sk=lambda label:name+"_"+label
        ship_by_id={r["shipment_id"]:r for r in sh}
        check(sk("shipment_keys"),len(ship_by_id)==len(sh) and all((r["po_id"],r["po_line"]) in order_by_key and r["factory_sku"]==order_by_key[r["po_id"],r["po_line"]]["factory_sku"] and r["dispatch_date"]>=order_by_key[r["po_id"],r["po_line"]]["order_date"] and r["shipped_qty"]>0 for r in sh))
        check(sk("serial_ancestry_and_unique"),len({r["serial_id"] for r in ss})==len(ss) and all(r["serial_id"] in allocated_by_id and r["shipment_id"] in ship_by_id and allocated_by_id[r["serial_id"]]["factory_sku"]==r["factory_sku"]==ship_by_id[r["shipment_id"]]["factory_sku"] and r["source_release_date"]==allocated_by_id[r["serial_id"]]["release_date"]<=ship_by_id[r["shipment_id"]]["dispatch_date"] for r in ss))
        ct=defaultdict(int)
        for r in ss:ct[r["shipment_id"]]+=1
        check(sk("shipment_quantity_equals_serials"),all(ct[r["shipment_id"]]==r["shipped_qty"] for r in sh))
        check(sk("receipt_contract"),len({r["receipt_id"] for r in grn})==len(grn)==len({r["shipment_id"] for r in grn}) and all(r["shipment_id"] in ship_by_id and r["accepted_qty"]+r["rejected_qty"]==ship_by_id[r["shipment_id"]]["shipped_qty"] and r["receipt_date"]==ship_by_id[r["shipment_id"]]["scheduled_receipt_date"]<=END and r["receipt_date"]>=ship_by_id[r["shipment_id"]]["dispatch_date"] and (r["po_id"],r["po_line"],r["factory_sku"],r["purchase_price_cents"])==tuple(ship_by_id[r["shipment_id"]][k] for k in ["po_id","po_line","factory_sku","purchase_price_cents"]) for r in grn))
        check(sk("complete_receipts"),{r["shipment_id"] for r in grn}=={r["shipment_id"] for r in sh if r["scheduled_receipt_date"]<=END})
        check(sk("line_reconciliation"),all(0<=r["on_time_received_qty"]<=r["received_qty"]<=r["dispatched_qty"]<=r["ordered_qty"] and r["ordered_qty"]==r["received_qty"]+r["in_transit_qty"]+r["open_po_qty"] for r in lines))
        check(sk("daily_unique_and_nonnegative"),len(ds)==365*len(PLAN)==len({(r["date"],r["factory_sku"]) for r in ds}) and all(v>=0 for r in ds for k,v in r.items() if isinstance(v,int)))
        prev={sku:[0]*5 for sku in PLAN}
        for r in ds:
            sku=r["factory_sku"];f,o,t,w,b=prev[sku]
            assert r["closing_factory_stock"]==f+r["reserved_units"]-r["dispatched"] and r["closing_open_po"]==o+r["po_ordered"]-r["dispatched"] and r["closing_in_transit"]==t+r["dispatched"]-r["received"]
            assert r["opening_warehouse_stock"]==w and r["opening_backlog"]==b and r["closing_warehouse_stock"]==w+r["received"]-r["fulfilled"] and r["closing_backlog"]==b+r["demand"]-r["fulfilled"] and r["same_day_filled"]<=r["demand"]
            prev[sku]=[r["closing_factory_stock"],r["closing_open_po"],r["closing_in_transit"],r["closing_warehouse_stock"],r["closing_backlog"]]
        check(sk("daily_stock_flow"),True)
        check(sk("annual_totals"),summary["po_ordered"]==sum(p["ordered_qty"] for p in orders)==summary["closing_open_po"]+summary["closing_in_transit"]+summary["received"] and sum(r["shipped_qty"] for r in sh)==summary["dispatched"]==len(ss) and sum(r["accepted_qty"] for r in grn)==summary["received"] and len(allocated)==summary["dispatched"]+summary["closing_factory_stock"] and summary["demand"]==summary["fulfilled"]+summary["closing_backlog"] and summary["received"]==summary["fulfilled"]+summary["closing_warehouse_stock"])
        check(sk("monthly_parity"),len(months)==72 and all(sum(r[k] for r in months)==summary[k] for k in ["po_ordered","dispatched","received","demand","fulfilled","same_day_filled","backlog_unit_days","po_lines","otif_lines"]))
    n,d=results["normal"],results["april_delay"]
    check("matched_shipments",[{k:v for k,v in r.items() if k not in ("scenario","scheduled_receipt_date")} for r in n[0]]==[{k:v for k,v in r.items() if k not in ("scenario","scheduled_receipt_date")} for r in d[0]])
    check("matched_serial_allocations",[{k:v for k,v in r.items() if k!="scenario"} for r in n[1]]==[{k:v for k,v in r.items() if k!="scenario"} for r in d[1]])
    check("isolated_delay",all((b["scheduled_receipt_date"]-a["scheduled_receipt_date"]).days==(5 if date(2025,4,1)<=a["dispatch_date"]<=date(2025,4,30) else 0) for a,b in zip(n[0],d[0])))
    check("demand_matched",[(r["date"],r["factory_sku"],r["demand"]) for r in n[3]]==[(r["date"],r["factory_sku"],r["demand"]) for r in d[3]])
    return checks

def main():
    import duckdb
    ap=argparse.ArgumentParser();ap.add_argument("--warehouse",type=Path,required=True);ap.add_argument("--out",type=Path,required=True);a=ap.parse_args()
    supplier,mapping=contract()
    db=a.warehouse/"factoryiq.duckdb";before=sha(db)
    val=json.loads((a.warehouse/"warehouse_validation.json").read_text());assert val["passed"] and val["source_scope"]=="annual_2025"
    con=duckdb.connect(str(db),read_only=True);con.execute("SET TimeZone='UTC'")
    meta=con.execute("select run_id,scenario_id,source_type,start_date,end_date from silver.stg_run_manifest").fetchall()
    assert len(meta)==1 and meta[0][1:]==("annual_baseline","synthetic",START,END)
    rel=con.execute("""select u.serial_id,u.sku,cast(timezone('America/Chicago',f.event_utc) as date) release_date, strftime(f.event_utc, '%Y-%m-%dT%H:%M:%S.%fZ') source_release_utc
       from silver.stg_finished_goods_movement f join silver.stg_unit u using(run_id,scenario_id,serial_id)
       where f.to_state='PACKED' order by u.sku,f.event_utc,u.serial_id""").fetchall()
    sku_totals=dict(con.execute("select sku,released_units from gold.mart_quality_by_sku").fetchall())
    ghost_orders=con.execute("select count(*) from silver.stg_customer_order_line where customer_id='CUS-GW'").fetchone()[0]
    con.close()
    assert ghost_orders==0 and len(rel)==20577==sum(sku_totals.values()) and len({r[0] for r in rel})==len(rel)
    releases=[dict(serial_id=x[0],factory_sku=x[1],release_date=x[2],source_release_utc=x[3]) for x in rel]
    assert all(START<=r["release_date"]<=END and r["factory_sku"] in PLAN for r in releases)
    assert all(sum(r["factory_sku"]==s for r in releases)==n for s,n in sku_totals.items())
    allocated=reserve(releases);assert all(sum(r["factory_sku"]==s for r in allocated)==n//5 for s,n in sku_totals.items())
    orders=make_orders(mapping)
    results={}
    for k,d in SCENARIOS.items():
        rows=replay(k,d,orders,allocated);results[k]=(*rows,*scope_summary(k,orders,rows[0],rows[2],rows[3]))
    checks=check_replay(orders,allocated,results)
    assert sha(db)==before;checks.update({"source_read_only":True,"annual_release_parity":True,"no_historical_ghost_orders":True,"supplier_and_catalog_pin":True,"reserve_fraction_by_sku":True})
    # Byte-stable output; dates serialized ISO and currency kept in integer cents.
    a.out.mkdir(parents=True,exist_ok=False)
    def write(name,rows):
        with (a.out/(name+".csv")).open("w",newline="") as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");w.writeheader();w.writerows(rows)
    write("sku_extension",mapping);write("purchase_order_lines",orders);write("reserved_serials",allocated)
    for pos,name in enumerate(["shipment_lines","shipment_serials","receipt_lines","daily_ledger","scenario_summary","supplier_scorecard","monthly_metrics"]):
        values=[r for x in results.values() for r in ([x[pos]] if pos==4 else x[pos])]
        write(name,values)
    # Materialize relational exchange separately; SQL validation parity and join examples.
    dbout=a.out/"supplier_replay.duckdb";c=duckdb.connect(str(dbout))
    for path in sorted(a.out.glob("*.csv")):
        c.execute(f'CREATE TABLE "{path.stem}" AS SELECT * FROM read_csv_auto(?,header=true,sample_size=-1)',[str(path)])
    p=c.execute("select scenario,sum(accepted_qty) from receipt_lines group by scenario order by scenario").fetchall()
    assert dict(p)=={x[4]["scenario"]:x[4]["received"] for x in results.values()}
    q=c.execute("select count(*) from shipment_serials s left join reserved_serials r using(serial_id) where r.serial_id is null").fetchone()[0]
    assert q==0;c.close();checks["independent_sql_receipt_parity"]=True;checks["sql_serial_anti_join"]=True
    report=dict(passed=all(checks.values()),checks=checks,source_type="synthetic",source_run=SOURCE_RUN,source_db_sha256=before,source_run_id=meta[0][0],ghost_source_commit=GHOST_COMMIT,ghost_supplier=supplier,existing_catalog_rows=2500,existing_ghost_orders=ghost_orders,total_released_serials=len(rel),reserved_serials=len(allocated),proposed_skus=mapping,summary=[x[4] for x in results.values()],monthly=[r for x in results.values() for r in x[6]],assumptions=dict(reserve="Every fifth released serial per SKU in alternate allocation, not additional historical shipments",po="Weekly Monday PO; 10 calendar-day promised receipt; demand at the promised date; fixed quantities independent of release outcomes",receiving="Two days standard transit; April dispatches delayed by five extra days; no rejections, receiving capacity or freight costs modeled",warehouse="Zero opening stock; prior backlog fulfilled first; no replenishment feedback; demand quantities match POs by design"))
    (a.out/"report.json").write_text(json.dumps(report,default=str,indent=2)+"\n")
    print(json.dumps({k:report[k] for k in ["passed","checks","reserved_serials","summary"]},default=str,indent=2))
if __name__=="__main__":main()
