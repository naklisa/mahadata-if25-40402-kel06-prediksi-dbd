"""Pengujian unit untuk pembersihan domain, lag 7 hari, split kronologis, metrik, dan zona risiko."""

import unittest
import numpy as np
import pandas as pd

from src.preprocess import add_strict_weekly_lag, chronological_split, clean_domain
from src.train_eval import classify_risk_zone, compute_metrics


class TestPipeline(unittest.TestCase):
    def test_clean_domain_nullifies_invalid_humidity(self):
        df = pd.DataFrame({
            "wilayah": ["1301654", "1301654"],
            "minggu": ["2024-02-25", "2024-03-03"],
            "kasus": [4.0, 6.0],
            "kelembapan": [105.0, 82.0],
        })
        cleaned = clean_domain(df)
        self.assertTrue(pd.isna(cleaned.loc[0, "kelembapan"]))
        self.assertEqual(cleaned.loc[1, "kelembapan"], 82.0)

    def test_strict_weekly_lag_rejects_gap_over_7_days(self):
        df = pd.DataFrame({
            "wilayah": ["1301654", "1301654", "1301654"],
            "minggu": pd.to_datetime(["2024-02-25", "2024-03-03", "2024-03-17"]),
            "kasus": [4.0, 6.0, 10.0],
        })
        lagged = add_strict_weekly_lag(df, col="kasus", lag_weeks=1)
        self.assertEqual(lagged.loc[1, "kasus_lag_1"], 4.0)
        self.assertTrue(pd.isna(lagged.loc[2, "kasus_lag_1"]))

    def test_chronological_split_has_no_overlap(self):
        df = pd.DataFrame({
            "wilayah": ["1301654"] * 4,
            "minggu": pd.to_datetime(["2024-02-25", "2024-03-03", "2024-03-10", "2024-03-17"]),
            "kasus": [4.0, 6.0, 9.0, 11.0],
        })
        tr, te = chronological_split(df, train_ratio=0.75)
        self.assertLess(tr["minggu"].max(), te["minggu"].min())

    def test_compute_metrics_and_risk_zone(self):
        m = compute_metrics(np.array([10.0, 20.0, 30.0]), np.array([12.0, 18.0, 30.0]))
        self.assertEqual(m["mae"], round((2 + 2 + 0) / 3, 4))
        inc_hi, zona_hi = classify_risk_zone(400, 100000)
        inc_lo, zona_lo = classify_risk_zone(20, 100000)
        self.assertEqual(zona_hi, "Tinggi")
        self.assertEqual(zona_lo, "Rendah")
        self.assertEqual(inc_hi, 400.0)
        self.assertEqual(inc_lo, 20.0)


if __name__ == "__main__":
    unittest.main()
