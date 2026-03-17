import os
import shutil
import tempfile
import unittest

from backend.services import generation_service
from backend.storage.local import LocalStorage


class TestGenerationService(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp(prefix="pca_test_gen_")
        self.storage = LocalStorage(
            os.path.join(self.tmp, "drive"),
            os.path.join(self.tmp, "output"),
        )

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_full_pipeline_with_sample_data(self) -> None:
        result = generation_service.generate_pca_draft(
            campaign_name="e2e_test",
            storage=self.storage,
            use_sample_data=True,
        )
        self.assertTrue(result.is_valid)
        self.assertTrue(os.path.exists(result.output_key))
        self.assertIn("executive_summary", result.insights)
        self.assertTrue(len(result.image_paths) >= 2)


if __name__ == "__main__":
    unittest.main()
