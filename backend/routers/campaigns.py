"""Campaign CRUD and file upload endpoints."""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from typing import Optional

from backend.dependencies import get_storage
from backend.services import data_service, taxonomy_service
from backend.storage.base import CampaignStorage

router = APIRouter(prefix="/api/campaigns", tags=["campaigns"])


@router.get("")
def list_campaigns(storage: CampaignStorage = Depends(get_storage)) -> dict:
    return {"campaigns": storage.list_campaigns()}


@router.get("/{campaign_name}/files")
def list_campaign_files(
    campaign_name: str,
    storage: CampaignStorage = Depends(get_storage),
) -> dict:
    if not storage.campaign_exists(campaign_name):
        raise HTTPException(status_code=404, detail=f"Campaign '{campaign_name}' not found")
    return {"files": storage.list_files(campaign_name)}


@router.post("/{campaign_name}/files")
async def upload_campaign_files(
    campaign_name: str,
    files: list[UploadFile] = File(...),
    storage: CampaignStorage = Depends(get_storage),
) -> dict:
    """Upload and classify campaign data files.

    Each file is validated against Spark taxonomy, then its role is inferred.
    """
    items = [(f.filename, f) for f in files]
    classified, unrecognized, duplicate_roles, taxonomy_errors = taxonomy_service.classify_bulk_files(items)

    if taxonomy_errors:
        raise HTTPException(
            status_code=422,
            detail={"message": "Spark taxonomy validation failed", "errors": taxonomy_errors},
        )
    if unrecognized:
        raise HTTPException(
            status_code=422,
            detail={"message": "Unrecognized files", "filenames": unrecognized},
        )

    missing = [r for r in ("media_metrics", "brand_lift", "campaign_brief") if r not in classified]
    if missing:
        raise HTTPException(
            status_code=422,
            detail={"message": "Missing required file types", "missing": missing},
        )

    media_file: UploadFile = classified["media_metrics"]
    brand_file: UploadFile = classified["brand_lift"]
    brief_file: UploadFile = classified["campaign_brief"]

    data_service.save_campaign_inputs(
        campaign_name,
        storage,
        media_metrics=(media_file.filename, await media_file.read()),
        brand_lift=(brand_file.filename, await brand_file.read()),
        campaign_brief=(brief_file.filename, await brief_file.read()),
    )

    warnings = []
    if duplicate_roles:
        warnings.append(f"Duplicate roles (last file used): {', '.join(sorted(set(duplicate_roles)))}")

    return {"status": "ok", "campaign": campaign_name, "warnings": warnings}


@router.post("/{campaign_name}/sample-data")
def create_sample_data(
    campaign_name: str,
    storage: CampaignStorage = Depends(get_storage),
) -> dict:
    data_service.create_sample_campaign_data(campaign_name, storage)
    return {"status": "ok", "campaign": campaign_name}
