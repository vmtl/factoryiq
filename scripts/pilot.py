"""Reproducible, minute-resolution synthetic manufacturing pilot; no external services."""
import argparse
import hashlib
import json
import math
import random
from collections import defaultdict, deque, Counter
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ("factory_design.json", "master_data.json", "pilot_policy.json")
ORDER = ("FIN", "ROT", "BAL", "ASM", "TST", "QC", "PKG")

def inputs(config_dir=None):
    config_dir = Path(config_dir) if config_dir is not None else ROOT / "config"
    raw = [(config_dir / name).read_bytes() for name in CONFIG]
    return [json.loads(b) for b in raw], hashlib.sha256(b"\0".join(raw)).hexdigest()

def simulate(seed=None, config_dir=None):
    (d, m, p), digest = inputs(config_dir)
    seed = p["seed"] if seed is None else seed
    rng = random.Random(seed)
    run = f"pilot-{seed}-{digest[:12]}"
    scenario = p["scenario_id"]
    prefix = (run, scenario, "synthetic")
    rows = defaultdict(list)
    def fact(table, *values):
        rows[table].append(prefix + values)
    def ident(table, tag):
        return f"{tag}-{len(rows[table])+1:07d}"
    facility = d["facility"]
    tz = ZoneInfo(facility["timezone"])
    begin, last = map(date.fromisoformat, (facility["pilot_start"], facility["pilot_end"]))
    days = (last-begin).days+1
    horizon = days*1440
    origin = datetime.combine(begin, time(), tzinfo=tz)
    def ts(minute):
        return (origin + timedelta(minutes=minute)).astimezone(timezone.utc)
    products = {x["sku"]: x for x in d["products"]}
    materials = {x["id"]: x for x in m["materials"]}
    suppliers = {x["id"]: x for x in m["suppliers"]}
    bom = {sku: [b for b in m["bom"] if b["sku"]==sku] for sku in products}
    rates = {e["id"]: e["hourly_rate_cents"] for e in m["employees"]}
    operators = {(e["resource_id"],e["shift"]): e["id"] for e in m["employees"] if e["resource_id"]}
    tech = next(e["id"] for e in m["employees"] if e["role"]=="maintenance_technician")
    prices = {x["sku"]:x["unit_price_cents"] for x in m["cost_model"]["price_list"]}
    routes = {sku:[s for s in ORDER if s in d["routing_minutes"][x["family"]]] for sku,x in products.items()}
    plan = p["daily_plan_by_sku"]
    daily_use = {mid:sum(plan[sku]*b["quantity"] for sku in products for b in bom[sku] if b["material_id"]==mid) for mid in materials}
    rows["material_supplier"]=[(x["id"],x["name"],x["lead_days"],x["currency"]) for x in m["suppliers"]]
    rows["product"]=[(x["sku"],x["family"],x["variant"],x["ghost_sku"]) for x in d["products"]]
    rows["material"]=[(x["id"],x["name"],x["supplier_id"],x["uom"],x["standard_cost_cents"]) for x in m["materials"]]
    rows["bom"]=[(x["sku"],x["revision"],x["material_id"],x["quantity"],x["uom"],x["issue_stage"],begin) for x in m["bom"]]
    rows["work_center"]=[(x["id"],x["name"],x["resources"]) for x in d["stations"]]
    rows["resource"]=[(x["id"],x["station_id"],x["asset_class"]) for x in m["resources"]]
    rows["routing"]=[(f,"R01",i+1,s,v[s]) for f,v in d["routing_minutes"].items() for i,s in enumerate(s for s in ORDER if s in v)]
    rows["employee"]=[(x["id"],x["role"],x["resource_id"],x["shift"],x["hourly_rate_cents"]) for x in m["employees"]]
    rows["customer"]=[(x["id"],x["name"],x["channel"],x["active_in_pilot"]) for x in m["customers"]]
    rows["run_manifest"]=[prefix+(seed,digest,"0.3.0",begin,last)]
    stock = defaultdict(deque)
    open_po = {}
    units = {}
    waiting = {s:deque() for s in ORDER}
    pending = {s:deque() for s in ORDER}
    orders = {sku:deque() for sku in products}
    fg = {sku:deque() for sku in products}
    workorders = {}
    po_records = []
    receipt_queue = defaultdict(list)
    resource = {}
    for x in m["resources"]:
        resource[x["id"]] = dict(x, job=None, until=0, down=None, state=None, state_start=None, run_since_pm=0,
            failure_left=max(1,int(rng.expovariate(1/(60*x["modeled_failure_interval_hours"])))))
    tech_until = -1
    tech_resource = None
    active_wip = 0
    serial_counter = 0
    counters = Counter()
    cost = m["cost_model"]

    def cost_event(kind, cents, t, u=None):
        fact("cost_event",ident("cost_event","C"),u["wo"] if u else None,u["id"] if u else None,kind,cents,ts(t))
    def receive(mid,qty,t,opening=False):
        lot=ident("material_lot","LOT")
        fact("material_lot",lot,mid,qty,ts(t),materials[mid]["standard_cost_cents"])
        stock[mid].append([lot,qty])
        fact("material_movement",ident("material_movement","MM"),lot,qty,"OPENING" if opening else "SUPPLIER","RAW",None,None,ts(t))
        return lot
    def available(mid):
        return sum(q for _,q in stock[mid])
    def requirements(sku,stage):
        return [b for b in bom[sku] if b["issue_stage"]==stage]
    def can_issue(sku,stage):
        return all(available(b["material_id"])>=b["quantity"] for b in requirements(sku,stage))
    def issue(u,stage,t):
        for b in requirements(u["sku"],stage):
            mid=b["material_id"]; left=b["quantity"]
            while left:
                lot,qty=stock[mid][0]; take=min(qty,left)
                fact("material_movement",ident("material_movement","MM"),lot,take,"RAW","WIP",u["wo"],u["id"],ts(t))
                u["lots"].append((lot,mid,take))
                cost_event("material_issue",take*materials[mid]["standard_cost_cents"],t,u)
                if qty==take: stock[mid].popleft()
                else: stock[mid][0][1]-=take
                left-=take
    for mid,usage in daily_use.items():
        lead=suppliers[materials[mid]["supplier_id"]]["lead_days"]
        receive(mid,usage*(math.ceil(lead*5/7)+p["opening_stock_buffer_workdays"]),0,True)
    def replenish(t):
        for mid,usage in daily_use.items():
            sup=suppliers[materials[mid]["supplier_id"]]; lead=sup["lead_days"]
            target=usage*(math.ceil(lead*5/7)+p["reorder_buffer_workdays"])
            position=available(mid)+sum(v["qty"] for v in open_po.values() if v["mid"]==mid)
            if position<target:
                qty=max(usage*p["order_lot_workdays"],target-position)
                po={"id":f"PO-{len(po_records)+1:06d}","mid":mid,"sup":sup["id"],"qty":qty,"start":t,"due":(t//1440+lead)*1440+300,"lot":None}
                po_records.append(po); open_po[po["id"]]=po
    def shift_at(t):
        day, minute=divmod(t,1440)
        if day>=days or (begin+timedelta(days=day)).weekday()>=5: return None,False
        for name,start in (("A",360),("B",840)):
            if start<=minute<start+480:
                off=p["break_start_minute_from_shift"]
                return name,start+off<=minute<start+off+30
        return None,False
    def block_end(t):
        minute=t%1440; start=360 if minute<840 else 840
        off=p["break_start_minute_from_shift"]
        return t-minute+(start+off if minute<start+off else start+480)
    def state(r,t,state):
        if r["state"]==state: return
        if r["state"] is not None:
            fact("resource_state_event",ident("resource_state_event","RS"),r["id"],ts(r["state_start"]),ts(t),r["state"],None)
        r["state"],r["state_start"]=state,t
    def close_unit(u,t,outcome):
        nonlocal active_wip
        u["disposition"]=outcome; active_wip-=1
        for lot,mid,qty in u["lots"]:
            fact("material_movement",ident("material_movement","MM"),lot,qty,"WIP","FG_COMPONENT" if outcome=="PACKED" else "SCRAP",u["wo"],u["id"],ts(t))
        fact("finished_goods_movement",ident("finished_goods_movement","FG"),u["id"],"WIP",outcome,ts(t))
        if outcome=="PACKED": fg[u["sku"]].append(u["id"])
    def complete(r,t):
        u,s,started,attempt,employee=r["job"]; r["job"]=None
        duration=t-started
        r["run_since_pm"]+=duration; r["failure_left"]-=duration
        failed=s in p["quality_fail_probability"] and rng.random()<p["quality_fail_probability"][s]
        result="FAIL" if failed else "PASS"
        fact("production_event",ident("production_event","PE"),u["id"],s,r["id"],employee,ts(started),ts(t),result,attempt)
        cost_event("direct_labor",round(duration*rates[employee]*(100+cost["labor_burden_pct"])/6000),t,u)
        cost_event("variable_overhead",round(duration*cost["variable_overhead_cents_per_resource_run_hour"]/60),t,u)
        if s in ("TST","QC"):
            fact("quality_event",ident("quality_event","QE"),u["id"],s,attempt,result,"FUNCTIONAL_FAIL" if failed and s=="TST" else "INSPECTION_FAIL" if failed else None,ts(t))
        if failed:
            if u["reworked"] or rng.random()<p["irrecoverable_failure_probability"]:
                close_unit(u,t,"SCRAP")
            else:
                u["reworked"]=True
                u["step"]=routes[u["sku"]].index("BAL" if products[u["sku"]]["family"]=="replacement_chra" else "ASM")
                waiting[routes[u["sku"]][u["step"]]].append(u)
        elif s=="PKG":
            close_unit(u,t,"PACKED")
        else:
            u["step"]+=1; waiting[routes[u["sku"]][u["step"]]].append(u)
        if r["failure_left"]<=0: r["down"]="CORRECTIVE"
        elif r["run_since_pm"]>=r["maintenance_interval_operating_hours"]*60: r["down"]="PREVENTIVE"
    def daily(t):
        day=t//1440
        for name,start in (("A",360),("B",840)):
            fact("shift_calendar",begin+timedelta(days=day),name,ts(day*1440+start),ts(day*1440+start+480),450)
        for i,(sku,qty) in enumerate(plan.items()):
            customer=[x["id"] for x in m["customers"] if x["active_in_pilot"]][(day+i)%3]
            demand=max(1,round(qty*rng.uniform(p["demand_multiplier_min"],p["demand_multiplier_max"])))
            oid=f"SO-{day+1:03d}-{i+1:02d}"
            if "fixed_demand_by_order" in p:
                fixed=p["fixed_demand_by_order"][oid]
                if fixed["sku"]!=sku or fixed["quantity"]<=0:
                    raise ValueError(f"Invalid fixed demand for {oid}")
                demand=fixed["quantity"]
            due=t+p["customer_due_days"]*1440
            fact("customer_order_line",oid,"1",customer,sku,demand,ts(t),ts(due),prices[sku])
            orders[sku].append({"id":oid,"left":demand,"due":due})
            wo=f"WO-{day+1:03d}-{i+1:02d}"
            workorders[wo]=(sku,qty)
            fact("work_order",wo,sku,"R01","R01",qty,ts(t))
            pending[routes[sku][0]].extend([(wo,sku)]*qty)
        replenish(t)
    def ship(t):
        for sku in products:
            while fg[sku] and orders[sku]:
                o=orders[sku][0]; n=min(o["left"],len(fg[sku]))
                shipid=ident("shipment_line","SH")
                fact("shipment_line",shipid,"1",o["id"],"1",sku,n,ts(t))
                for _ in range(n):
                    uid=fg[sku].popleft(); u=units[uid]; u["disposition"]="SHIPPED"
                    fact("shipment_serial",shipid,"1",uid)
                    fact("finished_goods_movement",ident("finished_goods_movement","FG"),uid,"PACKED","SHIPPED",ts(t))
                o["left"]-=n
                if not o["left"]: orders[sku].popleft()
                arrival=t+p["transit_days"]*1440
                if arrival<horizon: receipt_queue[arrival].append((shipid,n))
                counters["shipped"]+=n
    for t in range(horizon):
        day,minute=divmod(t,1440)
        workday=(begin+timedelta(days=day)).weekday()<5
        shift,brk=shift_at(t)
        for po in list(open_po.values()):
            if po["due"]==t:
                po["lot"]=receive(po["mid"],po["qty"],t); del open_po[po["id"]]
        for sid,n in receipt_queue.pop(t,[]):
            fact("receipt_ack",ident("receipt_ack","RC"),"1",sid,"1",n,0,ts(t))
        for r in resource.values():
            if r["job"] and r["until"]==t: complete(r,t)
        if tech_resource and tech_until==t:
            r=resource[tech_resource]
            if r["down"]=="CORRECTIVE":
                r["failure_left"]=max(1,int(rng.expovariate(1/(60*r["modeled_failure_interval_hours"]))))
            else: r["run_since_pm"]=0
            r["down"]=None; tech_resource=None
        if workday and minute==360: daily(t)
        if workday and minute==1320: ship(t)
        if workday and 480<=minute<960 and tech_resource is None:
            for r in resource.values():
                if not r["down"]: continue
                duration=r["modeled_repair_minutes"] if r["down"]=="CORRECTIVE" else p["preventive_maintenance_minutes"]
                if minute+duration>960: continue
                tech_resource=r["id"]; tech_until=t+duration
                fact("maintenance_event",ident("maintenance_event","MT"),r["id"],tech,r["down"],ts(t),ts(tech_until))
                break
        for r in resource.values():
            s=r["station_id"]
            if shift and not brk and not r["down"] and not r["job"]:
                u=waiting[s][0] if waiting[s] else None
                new=False
                if u is None and pending[s] and active_wip<p["wip_limit"]:
                    wo,sku=pending[s][0]
                    if can_issue(sku,"START"): new=True
                sku=u["sku"] if u else sku if new else None
                if sku and (s!="PKG" or can_issue(sku,"PKG")):
                    duration=d["routing_minutes"][products[sku]["family"]][s]
                    if t+duration<=block_end(t):
                        if new:
                            pending[s].popleft(); serial_counter+=1
                            uid=f"U-{serial_counter:07d}"
                            u={"id":uid,"sku":sku,"wo":wo,"step":0,"reworked":False,"attempts":Counter(),"lots":[],"disposition":"WIP"}
                            units[uid]=u; active_wip+=1; issue(u,"START",t)
                            fact("finished_goods_movement",ident("finished_goods_movement","FG"),uid,"NOT_STARTED","WIP",ts(t))
                        else: waiting[s].popleft()
                        if s=="PKG": issue(u,"PKG",t)
                        u["attempts"][s]+=1
                        r["job"]=(u,s,t,u["attempts"][s],operators[(r["id"],shift)])
                        r["until"]=t+duration
            st=None if not shift else "BREAK" if brk else "RUN" if r["job"] else "MAINT" if tech_resource==r["id"] else "DOWN" if r["down"] else "IDLE"
            state(r,t,st)
    for r in resource.values(): state(r,horizon,None)
    for u in units.values():
        fact("unit",u["id"],u["wo"],u["sku"],u["disposition"])
    for po in po_records:
        fact("supplier_purchase_order",po["id"],po["mid"],po["sup"],po["qty"],ts(po["start"]),ts(po["due"]),po["lot"])
    return rows

def write_database(rows, out, bulk=False):
    import duckdb
    out.mkdir(parents=True,exist_ok=True)
    path=out/"factoryiq.duckdb"
    if path.exists(): path.unlink()
    con=duckdb.connect(str(path))
    con.execute("SET TimeZone='UTC'")
    for file in sorted((ROOT/"sql").glob("00*.sql")): con.execute(file.read_text())
    # FK insertion order: facts generated chronologically but persisted in dependency order.
    tables=("material_supplier","product","material","bom","work_center","resource","routing","employee","customer","run_manifest","shift_calendar","customer_order_line","work_order","unit","production_event","resource_state_event","material_lot","material_movement","quality_event","finished_goods_movement","shipment_line","shipment_serial","receipt_ack","telemetry","cost_event","supplier_purchase_order","maintenance_event")
    con.execute("BEGIN")
    try:
        for table in tables:
            records=rows[table]
            if records:
                if bulk:
                    from bulk_load import copy_rows
                    copy_rows(con, table, records)
                else:
                    con.executemany(f"INSERT INTO {table} VALUES ("+",".join("?" for _ in records[0])+")",records)
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK"); con.close(); raise
    parquet=out/"parquet"; parquet.mkdir(exist_ok=True)
    for table in tables:
        dest=str((parquet/f"{table}.parquet").resolve()).replace("'","''")
        con.execute(f"COPY (SELECT * FROM {table} ORDER BY ALL) TO '{dest}' (FORMAT PARQUET, COMPRESSION ZSTD, OVERWRITE_OR_IGNORE TRUE)")
    return con

def main():
    from validate_pilot import validate
    ap=argparse.ArgumentParser()
    ap.add_argument("--seed",type=int)
    ap.add_argument("--out",type=Path,default=ROOT/"build"/"pilot")
    args=ap.parse_args()
    rows=simulate(args.seed)
    con=write_database(rows,args.out)
    report=validate(con)
    con.close()
    (args.out/"validation.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(json.dumps(report,indent=2,sort_keys=True))
    if not report["passed"]: raise SystemExit(1)

if __name__=="__main__": main()
