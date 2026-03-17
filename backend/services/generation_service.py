"""Unified PCA draft generation orchestrator.

Replaces the duplicate main() / run_pipeline() with a single entry point
that both CLI and API call.
"""

import os
import tempfile
from dataclasses import dataclass, field

from backend import config
from backend.services import chart_service, data_service, pptx_service, rag_service
from backend.storage.base import CampaignStorage


@dataclass
class GenerationResult:
    output_key: str
    image_paths: dict[str, str]
    insights: dict
    is_valid: bool
    chart_dir: str = ""
    errors: list[str] = field(default_factory=list)


def generate_pca_draft(
    campaign_name: str,
    storage: CampaignStorage,
    template_path: str | None = None,
    use_sample_data: bool = False,
) -> GenerationResult:
    """Run the full PCA generation pipeline.

    1. Optionally seed sample data
    2. Load campaign data from storage
    3. Generate insights via RAG (or mock)
    4. Generate charts into an isolated temp directory
    5. Build the PPTX draft
    6. Validate and persist
    """
    if use_sample_data:
        data_service.create_sample_campaign_data(campaign_name, storage)

    if template_path is None:
        template_path = os.path.join(config.TEMPLATE_ROOT, "PCA_TEMPLATE_SAMPLE.pptx")
        os.makedirs(config.TEMPLATE_ROOT, exist_ok=True)
        pptx_service.create_sample_template(template_path)

    if not os.path.exists(template_path):
        raise FileNotFoundError(f"Template not found: {template_path}")

    data = data_service.load_data(campaign_name, storage)
    insights = rag_service.call_rag_for_insights(data)

    chart_dir = tempfile.mkdtemp(prefix="pca_charts_")
    image_paths = chart_service.generate_all_charts(data, chart_dir)

    tmp_output = os.path.join(chart_dir, f"{campaign_name}_PCA_DRAFT.pptx")
    pptx_service.inject_content_into_pptx(template_path, tmp_output, insights, image_paths)
    is_valid = pptx_service.validate_draft(tmp_output, insights, image_paths)

    with open(tmp_output, "rb") as f:
        output_bytes = f.read()
    output_key = storage.save_output(campaign_name, f"{campaign_name}_PCA_DRAFT.pptx", output_bytes)

    return GenerationResult(
        output_key=output_key,
        image_paths=image_paths,
        insights=insights,
        is_valid=is_valid,
        chart_dir=chart_dir,
    )
