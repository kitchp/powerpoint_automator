"""PCA draft generation and download endpoints."""

import os

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse

from backend.dependencies import get_storage
from backend.services import generation_service
from backend.storage.base import CampaignStorage

router = APIRouter(prefix="/api/campaigns", tags=["generation"])


@router.post("/{campaign_name}/generate")
def generate_draft(
    campaign_name: str,
    template_path: str | None = Query(default=None),
    use_sample_data: bool = Query(default=False),
    storage: CampaignStorage = Depends(get_storage),
) -> dict:
    try:
        result = generation_service.generate_pca_draft(
            campaign_name=campaign_name,
            storage=storage,
            template_path=template_path,
            use_sample_data=use_sample_data,
        )
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    return {
        "status": "valid" if result.is_valid else "invalid",
        "campaign": campaign_name,
        "output_key": result.output_key,
        "image_paths": result.image_paths,
        "insights": result.insights,
    }


@router.get("/{campaign_name}/draft")
def download_draft(
    campaign_name: str,
    storage: CampaignStorage = Depends(get_storage),
) -> FileResponse:
    filename = f"{campaign_name}_PCA_DRAFT.pptx"
    try:
        draft_bytes = storage.read_output(campaign_name, filename)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"No draft found for campaign '{campaign_name}'")

    # FileResponse needs a real file path for LocalStorage
    # Write to a temp location for streaming (works for any storage backend)
    import tempfile

    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pptx")
    tmp.write(draft_bytes)
    tmp.close()

    return FileResponse(
        path=tmp.name,
        filename=filename,
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
    )
