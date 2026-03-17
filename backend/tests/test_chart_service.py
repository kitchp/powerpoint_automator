import os
import shutil
import tempfile
import unittest

import pandas as pd

from backend.services.chart_service import generate_visualization


class TestChartService(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp(prefix="pca_test_charts_")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_time_series_produces_line_chart(self) -> None:
        df = pd.DataFrame(
            {
                "date": pd.date_range("2025-01-01", periods=4, freq="W"),
                "ctr": [1.1, 1.5, 1.7, 2.0],
            }
        )
        out = generate_visualization(df, "ctr", self.tmp)
        self.assertTrue(os.path.exists(out))
        self.assertTrue(out.endswith("ctr_line.png"))

    def test_categorical_produces_bar_chart(self) -> None:
        df = pd.DataFrame(
            {
                "channel": ["Meta", "YouTube", "Meta", "TikTok"],
                "ctr": [1.2, 1.0, 1.6, 0.9],
            }
        )
        out = generate_visualization(df, "ctr", self.tmp)
        self.assertTrue(os.path.exists(out))
        self.assertTrue(out.endswith("ctr_bar.png"))

    def test_empty_dataframe_raises(self) -> None:
        with self.assertRaises(ValueError):
            generate_visualization(pd.DataFrame(), "ctr", self.tmp)


if __name__ == "__main__":
    unittest.main()
