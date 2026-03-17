"""Spark filename taxonomy validation and file-type inference.

Bug fix: the original enterprise branch was dead because split("_") broke
"Non-campaign Work" into ["Non-campaign", "Work"]. Fixed by rejoining parts
before matching.
"""

import os
import re
from typing import Optional


def infer_data_file_type(filename: str) -> Optional[str]:
    """Infer upload role from filename convention.

    Returns one of: media_metrics, brand_lift, campaign_brief, or None.
    """
    name = os.path.basename(filename).lower()
    stem, ext = os.path.splitext(name)

    if ext not in {".xlsx", ".csv", ".txt"}:
        return None

    if ext in {".xlsx", ".csv"}:
        if ("media" in stem and ("metric" in stem or "performance" in stem)) or stem.startswith("media_"):
            return "media_metrics"
        if ("brand" in stem and "lift" in stem) or "brandlift" in stem:
            return "brand_lift"

    if ext == ".txt":
        if "brief" in stem or "campaign_brief" in stem or "learning_agenda" in stem:
            return "campaign_brief"

    return None


def validate_spark_filename_taxonomy(filename: str) -> tuple[bool, str]:
    """Validate Spark naming taxonomy from filename stem.

    Accepted stems:
    - Enterprise/non-campaign:
      [INT|EXT]_Year_ENT_Non-campaign Work_Descriptor
    - Campaign-related:
      [INT|EXT]_Year_BU_Brand_Campaign_PlanningPhase_Market_Descriptor
    """
    stem = os.path.splitext(os.path.basename(filename))[0]
    parts = stem.split("_")

    if len(parts) < 4:
        return False, "Not enough underscore-separated segments."

    if parts[0] not in ("[INT]", "[EXT]"):
        return False, "First segment must be [INT] or [EXT]."

    if not re.fullmatch(r"\d{4}", parts[1] or ""):
        return False, "Second segment must be 4-digit year."

    # FIX: rejoin from part 2 onward so "Non-campaign Work" isn't split
    remainder = "_".join(parts[2:]).lower()
    if remainder.startswith("ent_non-campaign work"):
        tail = parts[2:]
        # ENT + "Non-campaign Work" = 2 segments; need at least one more for descriptor
        if len(tail) < 3:
            return False, "Enterprise format missing descriptor segment."
        return True, "enterprise_non_campaign"

    if len(parts) >= 8:
        return True, "campaign_related"

    return False, "Does not match enterprise or campaign-related Spark taxonomy."


def classify_bulk_files(
    filenames_and_objects: list[tuple[str, object]],
) -> tuple[dict[str, object], list[str], list[str], list[str]]:
    """Classify a batch of uploaded files by taxonomy + inferred type.

    Returns (classified, unrecognized, duplicate_roles, taxonomy_errors).
    Moved here from streamlit_app.py so the frontend has zero business logic.
    """
    classified: dict[str, object] = {}
    unrecognized: list[str] = []
    duplicate_roles: list[str] = []
    taxonomy_errors: list[str] = []

    for fname, obj in filenames_and_objects:
        is_valid, reason = validate_spark_filename_taxonomy(fname)
        if not is_valid:
            taxonomy_errors.append(f"{fname} ({reason})")
            continue

        role = infer_data_file_type(fname)
        if role is None:
            unrecognized.append(fname)
            continue
        if role in classified:
            duplicate_roles.append(role)
        classified[role] = obj

    return classified, unrecognized, duplicate_roles, taxonomy_errors
