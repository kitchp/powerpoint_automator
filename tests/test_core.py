import os
import shutil
import sys
import tempfile
import unittest

import pandas as pd

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from pca_generator import core


class TestVisualizationSelection(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.mkdtemp(prefix="pca_test_charts_")
        self.orig_chart_root = core.CHART_ROOT
        core.CHART_ROOT = self.tmp_dir

    def tearDown(self) -> None:
        core.CHART_ROOT = self.orig_chart_root
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_time_series_uses_line_chart_filename(self) -> None:
        df = pd.DataFrame(
            {
                "date": pd.date_range("2025-01-01", periods=4, freq="W"),
                "ctr": [1.1, 1.5, 1.7, 2.0],
            }
        )
        out_path = core.generate_visualization(df, "ctr")
        self.assertTrue(os.path.exists(out_path))
        self.assertTrue(out_path.endswith("ctr_line.png"))

    def test_categorical_uses_bar_chart_filename(self) -> None:
        df = pd.DataFrame(
            {
                "channel": ["Meta", "YouTube", "Meta", "TikTok"],
                "ctr": [1.2, 1.0, 1.6, 0.9],
            }
        )
        out_path = core.generate_visualization(df, "ctr")
        self.assertTrue(os.path.exists(out_path))
        self.assertTrue(out_path.endswith("ctr_bar.png"))


class TestDraftValidation(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.mkdtemp(prefix="pca_test_draft_")
        self.template_path = os.path.join(self.tmp_dir, "template.pptx")
        self.output_path = os.path.join(self.tmp_dir, "draft.pptx")
        self.orig_chart_root = core.CHART_ROOT
        core.CHART_ROOT = self.tmp_dir
        core.create_sample_template(self.template_path)

        self.insights = {
            "campaign_summary": {
                "flight_dates": "2025-01-01 to 2025-02-01",
                "budget": "$10,000",
                "audience": "18-34",
                "objective": "Awareness",
                "strategy": "Video first",
                "partners": "Meta",
                "kpis": "CTR, Reach",
            },
            "executive_summary": [
                "Meta delivered strongest CTR.",
                "18-24 saw strongest lift.",
                "Reallocate budget to top audiences.",
            ],
            "supporting_insights": [
                {
                    "takeaway": "Meta delivered strongest CTR.",
                    "insight_and_brand_implication": "Keep Meta weighted in the mix.",
                }
            ],
        }

    def tearDown(self) -> None:
        core.CHART_ROOT = self.orig_chart_root
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_validate_draft_passes_when_injected(self) -> None:
        image_df = pd.DataFrame(
            {"channel": ["Meta", "YouTube", "TikTok"], "ctr": [1.7, 1.2, 0.9]}
        )
        image_path = core.generate_visualization(image_df, "ctr")
        image_paths = {
            "[[CHART_CHANNEL_PERFORMANCE]]": image_path,
            "[[CHART_AUDIENCE_PERFORMANCE]]": image_path,
        }

        core.inject_content_into_pptx(self.template_path, self.output_path, self.insights, image_paths)

        self.assertTrue(core.validate_draft(self.output_path, self.insights, image_paths))

    def test_validate_draft_fails_when_placeholders_remain(self) -> None:
        shutil.copy(self.template_path, self.output_path)
        image_df = pd.DataFrame(
            {"channel": ["Meta", "YouTube", "TikTok"], "ctr": [1.7, 1.2, 0.9]}
        )
        image_path = core.generate_visualization(image_df, "ctr")
        image_paths = {
            "[[CHART_CHANNEL_PERFORMANCE]]": image_path,
            "[[CHART_AUDIENCE_PERFORMANCE]]": image_path,
        }

        self.assertFalse(core.validate_draft(self.output_path, self.insights, image_paths))


class TestDataAndRagModules(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.mkdtemp(prefix="pca_test_data_")
        self.orig_drive_root = core.DRIVE_SIM_ROOT
        core.DRIVE_SIM_ROOT = self.tmp_dir

    def tearDown(self) -> None:
        core.DRIVE_SIM_ROOT = self.orig_drive_root
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_load_data_returns_expected_structure(self) -> None:
        campaign_name = "unit_campaign"
        core.create_sample_campaign_data(campaign_name)
        loaded = core.load_data(campaign_name)

        self.assertIn("media_metrics", loaded)
        self.assertIn("brand_lift", loaded)
        self.assertIn("campaign_brief", loaded)
        self.assertFalse(loaded["media_metrics"].empty)
        self.assertFalse(loaded["brand_lift"].empty)
        self.assertTrue(len(loaded["campaign_brief"]) > 0)

    def test_call_rag_for_insights_returns_required_keys(self) -> None:
        campaign_name = "unit_campaign_rag"
        core.create_sample_campaign_data(campaign_name)
        loaded = core.load_data(campaign_name)

        # Ensure fallback/mock path is exercised in tests.
        old_key = os.environ.pop("GEMINI_API_KEY", None)
        try:
            insights = core.call_rag_for_insights(loaded)
        finally:
            if old_key is not None:
                os.environ["GEMINI_API_KEY"] = old_key

        self.assertIn("campaign_summary", insights)
        self.assertIn("executive_summary", insights)
        self.assertIn("supporting_insights", insights)
        self.assertEqual(len(insights["executive_summary"]), 3)
        self.assertTrue(len(insights["supporting_insights"]) >= 1)

    def test_load_data_supports_csv_inputs(self) -> None:
        campaign_name = "unit_campaign_csv"
        campaign_dir = os.path.join(core.DRIVE_SIM_ROOT, campaign_name)
        os.makedirs(campaign_dir, exist_ok=True)

        pd.DataFrame(
            {"date": ["2025-01-01", "2025-01-08"], "channel": ["Meta", "YouTube"], "ctr": [1.1, 1.4]}
        ).to_csv(os.path.join(campaign_dir, "media_metrics.csv"), index=False)
        pd.DataFrame(
            {"audience": ["18-24", "25-34"], "awareness_lift_pct": [4.2, 3.1]}
        ).to_csv(os.path.join(campaign_dir, "brand_lift.csv"), index=False)
        with open(os.path.join(campaign_dir, "campaign_brief.txt"), "w", encoding="utf-8") as file_obj:
            file_obj.write("Budget: $1000\nLearning Agenda:\n1) Test question\n")

        loaded = core.load_data(campaign_name)
        self.assertEqual(len(loaded["media_metrics"]), 2)
        self.assertEqual(len(loaded["brand_lift"]), 2)
        self.assertIn("Budget", loaded["campaign_brief"])

    def test_infer_data_file_type_from_filename(self) -> None:
        self.assertEqual(core.infer_data_file_type("Q3_media_metrics.xlsx"), "media_metrics")
        self.assertEqual(core.infer_data_file_type("campaign_media_performance.csv"), "media_metrics")
        self.assertEqual(core.infer_data_file_type("Q3_brand_lift.csv"), "brand_lift")
        self.assertEqual(core.infer_data_file_type("Q3_campaign_brief.txt"), "campaign_brief")
        self.assertIsNone(core.infer_data_file_type("random_notes.docx"))

    def test_validate_spark_filename_taxonomy(self) -> None:
        ok_campaign, _ = core.validate_spark_filename_taxonomy(
            "[EXT]_2025_MR_BrandX_CampaignA_Phase2_Germany_media_metrics.csv"
        )
        ok_enterprise, _ = core.validate_spark_filename_taxonomy(
            "[INT]_2025_ENT_Non-campaign Work_Project Everest_Q2 Analysis.xlsx"
        )
        bad, _ = core.validate_spark_filename_taxonomy("Q3_media_metrics.csv")

        self.assertTrue(ok_campaign)
        self.assertTrue(ok_enterprise)
        self.assertFalse(bad)


if __name__ == "__main__":
    unittest.main()
