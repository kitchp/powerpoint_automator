import unittest

from backend.services.taxonomy_service import (
    infer_data_file_type,
    validate_spark_filename_taxonomy,
)


class TestInferDataFileType(unittest.TestCase):
    def test_media_metrics_xlsx(self) -> None:
        self.assertEqual(infer_data_file_type("Q3_media_metrics.xlsx"), "media_metrics")

    def test_media_performance_csv(self) -> None:
        self.assertEqual(infer_data_file_type("campaign_media_performance.csv"), "media_metrics")

    def test_brand_lift_csv(self) -> None:
        self.assertEqual(infer_data_file_type("Q3_brand_lift.csv"), "brand_lift")

    def test_campaign_brief_txt(self) -> None:
        self.assertEqual(infer_data_file_type("Q3_campaign_brief.txt"), "campaign_brief")

    def test_unknown_extension(self) -> None:
        self.assertIsNone(infer_data_file_type("random_notes.docx"))

    def test_unknown_stem(self) -> None:
        self.assertIsNone(infer_data_file_type("something.csv"))


class TestSparkTaxonomy(unittest.TestCase):
    def test_campaign_related_valid(self) -> None:
        ok, label = validate_spark_filename_taxonomy(
            "[EXT]_2025_MR_BrandX_CampaignA_Phase2_Germany_media_metrics.csv"
        )
        self.assertTrue(ok)
        self.assertEqual(label, "campaign_related")

    def test_enterprise_valid(self) -> None:
        ok, label = validate_spark_filename_taxonomy(
            "[INT]_2025_ENT_Non-campaign Work_Project Everest_Q2 Analysis.xlsx"
        )
        self.assertTrue(ok)
        self.assertEqual(label, "enterprise_non_campaign")

    def test_simple_name_rejected(self) -> None:
        ok, _ = validate_spark_filename_taxonomy("Q3_media_metrics.csv")
        self.assertFalse(ok)

    def test_missing_descriptor_rejected(self) -> None:
        ok, reason = validate_spark_filename_taxonomy("[INT]_2025_ENT_Non-campaign Work.xlsx")
        self.assertFalse(ok)
        self.assertIn("descriptor", reason.lower())


if __name__ == "__main__":
    unittest.main()
