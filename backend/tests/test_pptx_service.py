import os
import shutil
import tempfile
import unittest

import pandas as pd

from backend.services.chart_service import generate_visualization
from backend.services.pptx_service import (
    create_sample_template,
    inject_content_into_pptx,
    validate_draft,
)


class TestPptxService(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp(prefix="pca_test_pptx_")
        self.template_path = os.path.join(self.tmp, "template.pptx")
        self.output_path = os.path.join(self.tmp, "draft.pptx")
        create_sample_template(self.template_path)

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
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _make_image_paths(self) -> dict[str, str]:
        df = pd.DataFrame({"channel": ["Meta", "YouTube", "TikTok"], "ctr": [1.7, 1.2, 0.9]})
        path = generate_visualization(df, "ctr", self.tmp)
        return {
            "[[CHART_CHANNEL_PERFORMANCE]]": path,
            "[[CHART_AUDIENCE_PERFORMANCE]]": path,
        }

    def test_inject_and_validate_passes(self) -> None:
        image_paths = self._make_image_paths()
        inject_content_into_pptx(self.template_path, self.output_path, self.insights, image_paths)
        self.assertTrue(validate_draft(self.output_path, self.insights, image_paths))

    def test_raw_template_fails_validation(self) -> None:
        shutil.copy(self.template_path, self.output_path)
        image_paths = self._make_image_paths()
        self.assertFalse(validate_draft(self.output_path, self.insights, image_paths))


if __name__ == "__main__":
    unittest.main()
