from abc import ABC, abstractmethod
from typing import BinaryIO


class CampaignStorage(ABC):
    """Interface for campaign file storage.

    All services go through this abstraction so the underlying backend
    (local filesystem, Google Drive, S3, ...) can be swapped by config alone.
    """

    # -- campaign-level operations --

    @abstractmethod
    def list_campaigns(self) -> list[str]: ...

    @abstractmethod
    def campaign_exists(self, campaign_name: str) -> bool: ...

    @abstractmethod
    def create_campaign(self, campaign_name: str) -> None: ...

    # -- input files (media_metrics, brand_lift, campaign_brief) --

    @abstractmethod
    def save_file(self, campaign_name: str, filename: str, content: BinaryIO) -> str:
        """Persist an input file. Returns a storage-specific key/path."""
        ...

    @abstractmethod
    def read_file(self, campaign_name: str, filename: str) -> bytes: ...

    @abstractmethod
    def list_files(self, campaign_name: str) -> list[str]: ...

    @abstractmethod
    def file_exists(self, campaign_name: str, filename: str) -> bool: ...

    # -- output artefacts (drafts, charts) --

    @abstractmethod
    def save_output(self, campaign_name: str, filename: str, content: bytes) -> str:
        """Persist a generated artefact. Returns a storage-specific key/path."""
        ...

    @abstractmethod
    def read_output(self, campaign_name: str, filename: str) -> bytes: ...
