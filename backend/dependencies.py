"""FastAPI dependency injection: provides a CampaignStorage instance."""

from functools import lru_cache

from backend import config
from backend.storage.base import CampaignStorage
from backend.storage.local import LocalStorage


@lru_cache(maxsize=1)
def get_storage() -> CampaignStorage:
    if config.STORAGE_BACKEND == "local":
        return LocalStorage(config.DRIVE_SIM_ROOT, config.OUTPUT_ROOT)
    # Future: elif config.STORAGE_BACKEND == "gdrive": return GoogleDriveStorage(...)
    raise ValueError(f"Unknown storage backend: {config.STORAGE_BACKEND}")
