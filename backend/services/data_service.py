"""Campaign data loading, saving, and sample generation.

All filesystem access goes through the CampaignStorage interface so the
backing store can be swapped without touching this module.
"""

import io
from typing import Optional

import pandas as pd

from backend.storage.base import CampaignStorage


def create_sample_campaign_data(campaign_name: str, storage: CampaignStorage) -> None:
    """Write sample media_metrics, brand_lift, and campaign_brief if they don't already exist."""
    storage.create_campaign(campaign_name)

    if not storage.file_exists(campaign_name, "media_metrics.xlsx"):
        media_df = pd.DataFrame(
            {
                "date": pd.date_range("2025-07-01", periods=8, freq="W"),
                "channel": ["Meta", "YouTube", "TikTok", "Meta", "YouTube", "TikTok", "Meta", "YouTube"],
                "audience": ["18-24", "25-34", "35-44", "18-24", "25-34", "35-44", "18-24", "25-34"],
                "impressions": [210000, 180000, 150000, 240000, 200000, 170000, 260000, 220000],
                "clicks": [4200, 2900, 2100, 5200, 3600, 2800, 6100, 3900],
                "spend": [12000, 11000, 9800, 13000, 12000, 10500, 13500, 12500],
                "ctr": [2.0, 1.61, 1.4, 2.17, 1.8, 1.65, 2.35, 1.77],
            }
        )
        buf = io.BytesIO()
        media_df.to_excel(buf, index=False)
        buf.seek(0)
        storage.save_file(campaign_name, "media_metrics.xlsx", buf)

    if not storage.file_exists(campaign_name, "brand_lift.xlsx"):
        brand_df = pd.DataFrame(
            {
                "audience": ["18-24", "25-34", "35-44"],
                "awareness_lift_pct": [6.2, 4.8, 3.1],
                "consideration_lift_pct": [4.4, 3.6, 2.2],
                "purchase_intent_lift_pct": [2.1, 1.8, 1.1],
            }
        )
        buf = io.BytesIO()
        brand_df.to_excel(buf, index=False)
        buf.seek(0)
        storage.save_file(campaign_name, "brand_lift.xlsx", buf)

    if not storage.file_exists(campaign_name, "campaign_brief.txt"):
        brief = (
            "Campaign Name: Q3 Brand Awareness Campaign\n"
            "Flight dates: 2025-07-01 to 2025-08-31\n"
            "Budget: $95,000\n"
            "Audience: Adults 18-44, interest-based lookalikes\n"
            "Objective: Increase unaided brand awareness and consideration\n"
            "Strategy: Multi-channel video + static retargeting sequence\n"
            "Partners: Meta, YouTube, TikTok, Nielsen\n"
            "KPIs: Reach, CTR, Awareness Lift, Consideration Lift\n"
            "Learning Agenda:\n"
            "1) Which channels drove the strongest efficiency and scale?\n"
            "2) Which audience cohorts showed the strongest lift?\n"
            "3) What should we optimize in the next flight?\n"
        )
        storage.save_file(campaign_name, "campaign_brief.txt", io.BytesIO(brief.encode("utf-8")))


def _resolve_first_existing(campaign_name: str, candidates: list[str], storage: CampaignStorage) -> Optional[str]:
    for name in candidates:
        if storage.file_exists(campaign_name, name):
            return name
    return None


def load_data(campaign_name: str, storage: CampaignStorage) -> dict:
    """Load media metrics, brand lift, and campaign brief for a campaign.

    Returns a dict with campaign_name, media_metrics (DataFrame),
    brand_lift (DataFrame), and campaign_brief (str).
    """
    media_file = _resolve_first_existing(campaign_name, ["media_metrics.xlsx", "media_metrics.csv"], storage)
    brand_file = _resolve_first_existing(campaign_name, ["brand_lift.xlsx", "brand_lift.csv"], storage)
    brief_file = "campaign_brief.txt"

    missing: list[str] = []
    if media_file is None:
        missing.append("media_metrics.xlsx|csv")
    if not storage.file_exists(campaign_name, brief_file):
        missing.append("campaign_brief.txt")
    brand_exists = brand_file is not None
    if not brand_exists:
        missing.append("brand_lift.xlsx|csv")
    if missing:
        raise FileNotFoundError(
            f"Missing campaign files for '{campaign_name}': {missing}. "
            "Upload the files or use sample generation."
        )

    media_bytes = storage.read_file(campaign_name, media_file)
    if media_file.endswith(".csv"):
        media_df = pd.read_csv(io.BytesIO(media_bytes))
    else:
        media_df = pd.read_excel(io.BytesIO(media_bytes))

    brand_bytes = storage.read_file(campaign_name, brand_file)
    if brand_file.endswith(".csv"):
        brand_df = pd.read_csv(io.BytesIO(brand_bytes))
    else:
        brand_df = pd.read_excel(io.BytesIO(brand_bytes))

    brief_txt = storage.read_file(campaign_name, brief_file).decode("utf-8")

    return {
        "campaign_name": campaign_name,
        "media_metrics": media_df,
        "brand_lift": brand_df,
        "campaign_brief": brief_txt,
    }


def save_campaign_inputs(
    campaign_name: str,
    storage: CampaignStorage,
    media_metrics: Optional[tuple[str, bytes]] = None,
    brand_lift: Optional[tuple[str, bytes]] = None,
    campaign_brief: Optional[tuple[str, bytes]] = None,
) -> None:
    """Persist uploaded input files into storage.

    Each optional arg is a (original_filename, raw_bytes) tuple.
    """
    storage.create_campaign(campaign_name)

    if media_metrics:
        orig_name, raw = media_metrics
        ext = orig_name.rsplit(".", 1)[-1].lower()
        if ext not in ("xlsx", "csv"):
            raise ValueError("media_metrics file must be .xlsx or .csv")
        storage.save_file(campaign_name, f"media_metrics.{ext}", io.BytesIO(raw))

    if brand_lift:
        orig_name, raw = brand_lift
        ext = orig_name.rsplit(".", 1)[-1].lower()
        if ext not in ("xlsx", "csv"):
            raise ValueError("brand_lift file must be .xlsx or .csv")
        storage.save_file(campaign_name, f"brand_lift.{ext}", io.BytesIO(raw))

    if campaign_brief:
        orig_name, raw = campaign_brief
        if not orig_name.lower().endswith(".txt"):
            raise ValueError("campaign_brief file must be .txt")
        storage.save_file(campaign_name, "campaign_brief.txt", io.BytesIO(raw))
