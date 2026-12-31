import unittest

import pandas as pd
from streamlit.testing.v1 import AppTest

from analytics_metrics import CHANNEL, REVENUE, UNITS, performance, validate


class DashboardTests(unittest.TestCase):
    def test_weighted_and_zero(self):
        data = pd.read_excel("Cleaned Product Performance.xlsx", nrows=2)
        data[REVENUE] = [100, 100]
        data[UNITS] = [1, 9]
        data["Clicks"] = [1, 19]
        data["Budget"] = [10, 40]
        data["Conversions"] = [0, 0]
        row = performance(data).iloc[0]
        self.assertEqual(row["Revenue per unit"], 20)
        self.assertEqual(row["Revenue per click"], 10)
        self.assertEqual(row.ROAS, 4)
        self.assertTrue(pd.isna(row["Cost per conversion"]))
        with self.assertRaises(ValueError):
            validate(data.drop(columns=CHANNEL))

    def test_views_and_filters(self):
        app = AppTest.from_file("Product_Performance_MidProject.py", default_timeout=45).run()
        self.assertFalse(app.exception or app.error)
        self.assertEqual(app.metric[2].value, "4.83×")
        self.assertEqual(app.metric[3].value, "20.11%")
        for i, page in enumerate(app.radio[0].options):
            app.radio[0].set_value(page).run()
            self.assertFalse(app.exception or app.error)
            self.assertTrue(app.get("plotly_chart"))
            if i == 2:
                self.assertEqual([m.value for m in app.metric[4:]],
                                 ["Facebook", "Facebook", "Affiliate"])
            if i == 4:
                self.assertEqual(app.dataframe[0].value.iloc[0, 0], 959)
                self.assertEqual(len(app.dataframe[1].value), 10000)
        app.multiselect[0].select("Affiliate").run()
        app.radio[0].set_value("Executive Overview").run()
        self.assertEqual(app.metric[2].value, "6.12×")
        app.slider[2].set_range(501., 501.).run()
        self.assertTrue(app.warning)
        app.button[0].click().run()
        self.assertEqual(app.metric[2].value, "4.83×")
