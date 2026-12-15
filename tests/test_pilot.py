import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from pilot import simulate, inputs

class PilotTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=simulate()
    def test_reproducible(self):
        self.assertEqual(self.rows,simulate())
    def test_master_plan(self):
        (design,master,policy),_=inputs()
        self.assertEqual(sum(policy["daily_plan_by_sku"].values()),80)
        self.assertEqual(set(policy["daily_plan_by_sku"]),{p["sku"] for p in design["products"]})
        self.assertEqual(len(master["employees"]),27)
    def test_core_not_empty(self):
        for name in ("unit","production_event","material_movement","supplier_purchase_order","maintenance_event","quality_event","shipment_serial"):
            self.assertTrue(self.rows[name],name)
    def test_workday_count(self):
        self.assertEqual(len(self.rows["shift_calendar"]),46)

if __name__=="__main__": unittest.main()
