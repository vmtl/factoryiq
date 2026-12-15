import unittest
from fractions import Fraction
from planning import released,plan_week,settle

class InventoryTests(unittest.TestCase):
    def test_yield_floor(self):
        self.assertEqual(released(11,Fraction(9,10)),9)
    def test_settlement_fifo_and_conservation(self):
        s=settle(2,5,10,10,Fraction(9,10))
        self.assertEqual(s["prior_backlog_shipped"],5)
        self.assertEqual(s["current_demand_shipped"],6)
        self.assertEqual(s["ending_backlog"],4)
        self.assertEqual(s["ending_fg"],0)
    def test_carryover(self):
        s=settle(10,0,3,0,Fraction(9,10))
        self.assertEqual(s["ending_fg"],7)
        s2=settle(s["ending_fg"],s["ending_backlog"],9,0,Fraction(9,10))
        self.assertEqual(s2["ending_backlog"],2)
    def test_caps_and_backlog_priority(self):
        z={"a":0,"b":0}
        req,alloc,mins=plan_week("net_forecast",z,{"a":1,"b":0},{"a":5,"b":10},z,
            {"a":Fraction(1),"b":Fraction(1)},{"a":{"BAL":2},"b":{"BAL":2}},
            {"BAL":2},10,10,{})
        self.assertEqual(alloc,{"a":1,"b":0})
        self.assertEqual(mins,{"BAL":2})
    def test_stock_capacity_conservative(self):
        z={"a":0}
        req,alloc,mins=plan_week("net_forecast",{"a":8},z,{"a":20},z,{"a":Fraction(1)},
            {"a":{"BAL":2}},{"BAL":100},20,10,{})
        self.assertEqual(alloc["a"],2)
    def test_netting_inventory(self):
        req,alloc,mins=plan_week("net_forecast",{"a":8},{"a":0},{"a":5},{"a":0},
            {"a":Fraction(1)},{"a":{"BAL":2}},{"BAL":100},20,50,{})
        self.assertEqual(req["a"],0)
        self.assertEqual(alloc["a"],0)

if __name__=="__main__":
    unittest.main()
