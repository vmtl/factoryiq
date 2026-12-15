import unittest
from datetime import date
from replay import reserve, replay, scope_summary, check_replay, make_orders, PLAN, SCENARIOS, contract
class ReplayTests(unittest.TestCase):
    def test_every_fifth_within_sku(self):
        rows=[dict(factory_sku=s,serial_id=f"{s}-{i}",release_date=date(2025,1,1)) for s in PLAN for i in range(1,12)]
        self.assertEqual(len(reserve(rows)),12)
        self.assertTrue(all(r["serial_id"].endswith(("-5","-10")) for r in reserve(rows)))
    def test_contract(self):
        s,m=contract()
        self.assertEqual(s["supplier_id"],"SUP-003");self.assertEqual(len(m),6)
        self.assertTrue(all(p["proposed_ghost_sku"].startswith("GW-X-") for p in m))
    def test_matched_and_late_receipt(self):
        _,m=contract();orders=make_orders(m)
        alloc=[dict(factory_sku=s,serial_id=f"{s}-{i}",release_date=date(2025,1,1)) for s in PLAN for i in range(PLAN[s]*52)]
        result={}
        for name,d in SCENARIOS.items():
            rows=replay(name,d,orders,alloc)
            result[name]=(*rows,*scope_summary(name,orders,rows[0],rows[2],rows[3]))
        self.assertTrue(all(check_replay(orders,alloc,result).values()))
        self.assertEqual(result["normal"][4]["otif_pct"],100)
        self.assertLess(result["april_delay"][4]["otif_pct"],100)
        self.assertGreater(result["april_delay"][4]["backlog_unit_days"],0)
    def test_no_inventory_no_shipments(self):
        _,m=contract();orders=make_orders(m)
        ships,serials,receipts,daily=replay("normal",0,orders,[])
        self.assertEqual((ships,serials,receipts),([],[],[]))
        self.assertEqual(sum(r["closing_backlog"] for r in daily if r["date"]==date(2025,12,31)),sum(p["ordered_qty"] for p in orders))
if __name__=="__main__":unittest.main()
