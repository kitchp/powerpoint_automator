import os
import shutil
import tempfile
import unittest

from backend.services import data_service, rag_service
from backend.storage.local import LocalStorage


class TestRagService(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp(prefix="pca_test_rag_")
        self.storage = LocalStorage(
            os.path.join(self.tmp, "drive"),
            os.path.join(self.tmp, "output"),
        )
        data_service.create_sample_campaign_data("rag_camp", self.storage)
        self.data = data_service.load_data("rag_camp", self.storage)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_mock_returns_required_keys(self) -> None:
        insights = rag_service.mock_llm_response(self.data)
        self.assertIn("campaign_summary", insights)
        self.assertIn("executive_summary", insights)
        self.assertIn("supporting_insights", insights)
        self.assertEqual(len(insights["executive_summary"]), 3)
        self.assertTrue(len(insights["supporting_insights"]) >= 1)

    def test_call_rag_falls_back_to_mock(self) -> None:
        old_key = os.environ.pop("GEMINI_API_KEY", None)
        try:
            insights = rag_service.call_rag_for_insights(self.data)
        finally:
            if old_key is not None:
                os.environ["GEMINI_API_KEY"] = old_key

        self.assertIn("campaign_summary", insights)
        self.assertIn("executive_summary", insights)
        self.assertIn("supporting_insights", insights)

    def test_build_prompt_contains_brief(self) -> None:
        prompt = rag_service.build_rag_prompt(self.data)
        self.assertIn("Campaign Brief:", prompt)
        self.assertIn("Media Performance Summary", prompt)


if __name__ == "__main__":
    unittest.main()
