import os
from typing import BinaryIO

from backend.storage.base import CampaignStorage


class LocalStorage(CampaignStorage):
    """Stores campaign data on the local filesystem (the current drive_sim/ behaviour)."""

    def __init__(self, drive_root: str, output_root: str) -> None:
        self.drive_root = drive_root
        self.output_root = output_root
        os.makedirs(self.drive_root, exist_ok=True)
        os.makedirs(self.output_root, exist_ok=True)

    def _campaign_dir(self, campaign_name: str) -> str:
        return os.path.join(self.drive_root, campaign_name)

    def _output_dir(self, campaign_name: str) -> str:
        return os.path.join(self.output_root, campaign_name)

    # -- campaigns --

    def list_campaigns(self) -> list[str]:
        if not os.path.isdir(self.drive_root):
            return []
        return sorted(
            d
            for d in os.listdir(self.drive_root)
            if os.path.isdir(os.path.join(self.drive_root, d))
        )

    def campaign_exists(self, campaign_name: str) -> bool:
        return os.path.isdir(self._campaign_dir(campaign_name))

    def create_campaign(self, campaign_name: str) -> None:
        os.makedirs(self._campaign_dir(campaign_name), exist_ok=True)

    # -- input files --

    def save_file(self, campaign_name: str, filename: str, content: BinaryIO) -> str:
        self.create_campaign(campaign_name)
        path = os.path.join(self._campaign_dir(campaign_name), filename)
        with open(path, "wb") as f:
            f.write(content.read() if hasattr(content, "read") else content)
        return path

    def read_file(self, campaign_name: str, filename: str) -> bytes:
        path = os.path.join(self._campaign_dir(campaign_name), filename)
        if not os.path.exists(path):
            raise FileNotFoundError(f"{filename} not found for campaign '{campaign_name}'")
        with open(path, "rb") as f:
            return f.read()

    def list_files(self, campaign_name: str) -> list[str]:
        d = self._campaign_dir(campaign_name)
        if not os.path.isdir(d):
            return []
        return sorted(os.listdir(d))

    def file_exists(self, campaign_name: str, filename: str) -> bool:
        return os.path.exists(os.path.join(self._campaign_dir(campaign_name), filename))

    # -- outputs --

    def save_output(self, campaign_name: str, filename: str, content: bytes) -> str:
        out_dir = self._output_dir(campaign_name)
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, filename)
        with open(path, "wb") as f:
            f.write(content)
        return path

    def read_output(self, campaign_name: str, filename: str) -> bytes:
        path = os.path.join(self._output_dir(campaign_name), filename)
        if not os.path.exists(path):
            raise FileNotFoundError(f"Output {filename} not found for campaign '{campaign_name}'")
        with open(path, "rb") as f:
            return f.read()
