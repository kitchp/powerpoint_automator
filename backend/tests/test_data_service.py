import os
import shutil
import tempfile
import unittest

from backend.services import data_service
from backend.storage.local import LocalStorage


class TestDataService(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp(prefix="pca_test_data_")
        self.drive = os.path.join(self.tmp, "drive")
        self.output = os.path.join(self.tmp, "output")
        self.storage = LocalStorage(self.drive, self.output)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_create_and_load_sample(self) -> None:
        data_service.create_sample_campaign_data("test_camp", self.storage)
        loaded = data_service.load_data("test_camp", self.storage)

        self.assertIn("media_metrics", loaded)
        self.assertIn("brand_lift", loaded)
        self.assertIn("campaign_brief", loaded)
        self.assertFalse(loaded["media_metrics"].empty)
        self.assertFalse(loaded["brand_lift"].empty)
        self.assertTrue(len(loaded["campaign_brief"]) > 0)

    def test_load_data_missing_raises(self) -> None:
        self.storage.create_campaign("empty_camp")
        with self.assertRaises(FileNotFoundError):
            data_service.load_data("empty_camp", self.storage)

    def test_save_campaign_inputs(self) -> None:
        data_service.save_campaign_inputs(
            "input_camp",
            self.storage,
            media_metrics=("test.csv", b"a,b\n1,2"),
            brand_lift=("lift.csv", b"x,y\n3,4"),
            campaign_brief=("brief.txt", b"Budget: $1000"),
        )
        self.assertTrue(self.storage.file_exists("input_camp", "media_metrics.csv"))
        self.assertTrue(self.storage.file_exists("input_camp", "brand_lift.csv"))
        self.assertTrue(self.storage.file_exists("input_camp", "campaign_brief.txt"))


if __name__ == "__main__":
    unittest.main()
