import unittest
from models import METHODS,predict,metrics,select_method,residual_buffer,coverage_target

class ForecastTests(unittest.TestCase):
    def test_baselines(self):
        h=[1,2,3,4,5]
        self.assertEqual(predict("last_week",h,10,.3),5)
        self.assertEqual(predict("moving_average_4",h,10,.3),3.5)
        self.assertEqual(predict("expanding_mean",h,10,.3),3)
        self.assertEqual(predict("fixed_plan_reference",h,10,.3),10)
        self.assertEqual(predict("exponential_smoothing",[5]*5,10,.3),5)
    def test_metrics_no_cancellation(self):
        r=metrics([{"forecast_units":8,"actual_units":10},{"forecast_units":12,"actual_units":10}])
        self.assertEqual(r["wape_pct"],20)
        self.assertEqual(r["bias_pct"],0)
        self.assertEqual(r["mae_units"],2)
    def test_zero_denominator(self):
        self.assertIsNone(metrics([{"forecast_units":3,"actual_units":0}])["wape_pct"])
    def test_selection_ignores_test(self):
        rows=[]
        for i,m in enumerate(METHODS):
            rows.append({"split":"validation","method":m,"actual_units":10,"forecast_units":10+i})
            rows.append({"split":"test","method":m,"actual_units":999,"forecast_units":0})
        self.assertEqual(select_method(rows)[0],METHODS[0])
    def test_buffer_and_balance(self):
        rows=[{"actual_units":a,"forecast_units":10} for a in [8,10,11,12,20]]
        self.assertEqual(residual_buffer(rows,.8),2)
        self.assertEqual(residual_buffer(rows,.9),10)
        self.assertEqual(coverage_target(10.2,2,15),{"target_units":13,"shortfall_units":2,"excess_units":0,"covered":False})
        self.assertEqual(coverage_target(10.2,2,8),{"target_units":13,"shortfall_units":0,"excess_units":5,"covered":True})
    def test_invalid_history(self):
        for x in ([1,2,3],[1,2,-1,3]):
            with self.assertRaises(ValueError):
                predict("last_week",x,10,.3)

if __name__=="__main__":
    unittest.main()
