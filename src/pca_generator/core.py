import json
import os
import re
import shutil
from datetime import datetime
from typing import Dict, Optional

# Keep matplotlib/font cache writable in sandboxed environments.
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
LOCAL_CACHE_ROOT = os.path.join(PROJECT_ROOT, ".cache")
os.makedirs(LOCAL_CACHE_ROOT, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", os.path.join(LOCAL_CACHE_ROOT, "matplotlib"))
os.environ.setdefault("XDG_CACHE_HOME", LOCAL_CACHE_ROOT)

import pandas as pd
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

try:
    from google import genai  # google-genai package
except ImportError:
    genai = None


DRIVE_SIM_ROOT = os.path.join(PROJECT_ROOT, "drive_sim")
OUTPUT_ROOT = os.path.join(PROJECT_ROOT, "outputs")
CHART_ROOT = os.path.join(PROJECT_ROOT, "charts")


def ensure_dirs() -> None:
    os.makedirs(DRIVE_SIM_ROOT, exist_ok=True)
    os.makedirs(OUTPUT_ROOT, exist_ok=True)
    os.makedirs(CHART_ROOT, exist_ok=True)


def create_sample_campaign_data(campaign_name: str) -> None:
    campaign_dir = os.path.join(DRIVE_SIM_ROOT, campaign_name)
    os.makedirs(campaign_dir, exist_ok=True)

    media_path = os.path.join(campaign_dir, "media_metrics.xlsx")
    brand_lift_path = os.path.join(campaign_dir, "brand_lift.xlsx")
    brief_path = os.path.join(campaign_dir, "campaign_brief.txt")

    if not os.path.exists(media_path):
        media_df = pd.DataFrame(
            {
                "date": pd.date_range("2025-07-01", periods=8, freq="W"),
                "channel": [
                    "Meta",
                    "YouTube",
                    "TikTok",
                    "Meta",
                    "YouTube",
                    "TikTok",
                    "Meta",
                    "YouTube",
                ],
                "audience": [
                    "18-24",
                    "25-34",
                    "35-44",
                    "18-24",
                    "25-34",
                    "35-44",
                    "18-24",
                    "25-34",
                ],
                "impressions": [210000, 180000, 150000, 240000, 200000, 170000, 260000, 220000],
                "clicks": [4200, 2900, 2100, 5200, 3600, 2800, 6100, 3900],
                "spend": [12000, 11000, 9800, 13000, 12000, 10500, 13500, 12500],
                "ctr": [2.0, 1.61, 1.4, 2.17, 1.8, 1.65, 2.35, 1.77],
            }
        )
        media_df.to_excel(media_path, index=False)

    if not os.path.exists(brand_lift_path):
        brand_df = pd.DataFrame(
            {
                "audience": ["18-24", "25-34", "35-44"],
                "awareness_lift_pct": [6.2, 4.8, 3.1],
                "consideration_lift_pct": [4.4, 3.6, 2.2],
                "purchase_intent_lift_pct": [2.1, 1.8, 1.1],
            }
        )
        brand_df.to_excel(brand_lift_path, index=False)

    if not os.path.exists(brief_path):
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
        with open(brief_path, "w", encoding="utf-8") as file_obj:
            file_obj.write(brief)


def create_sample_template(template_path: str) -> None:
    if os.path.exists(template_path):
        return

    prs = Presentation()
    layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(layout)

    title_box = slide.shapes.add_textbox(left=400000, top=200000, width=8500000, height=500000)
    title_box.text_frame.text = "PCA Draft Template"

    summary_box = slide.shapes.add_textbox(left=400000, top=900000, width=8500000, height=1700000)
    summary_box.text_frame.text = "[[EXECUTIVE_SUMMARY]]"

    detail_box = slide.shapes.add_textbox(left=400000, top=2800000, width=8500000, height=2000000)
    detail_box.text_frame.text = (
        "Budget: [[BUDGET]]\n"
        "Flight Dates: [[FLIGHT_DATES]]\n"
        "Audience: [[AUDIENCE]]\n"
        "Objective: [[OBJECTIVE]]\n"
        "Strategy: [[STRATEGY]]\n"
        "Partners: [[PARTNERS]]\n"
        "KPIs: [[KPIS]]"
    )

    insight_box = slide.shapes.add_textbox(left=400000, top=5000000, width=8500000, height=1800000)
    insight_box.text_frame.text = "[[SUPPORTING_INSIGHTS]]"

    chart_slide = prs.slides.add_slide(layout)
    chart_slide.shapes.add_textbox(left=400000, top=200000, width=8500000, height=500000).text_frame.text = (
        "Performance Charts"
    )
    chart_slide.shapes.add_textbox(left=600000, top=900000, width=4200000, height=2500000).text_frame.text = (
        "[[CHART_CHANNEL_PERFORMANCE]]"
    )
    chart_slide.shapes.add_textbox(left=5000000, top=900000, width=4200000, height=2500000).text_frame.text = (
        "[[CHART_AUDIENCE_PERFORMANCE]]"
    )

    prs.save(template_path)


def summarize_dataframe(df: pd.DataFrame, max_rows: int = 8) -> str:
    if df.empty:
        return "No rows available."
    return df.head(max_rows).to_csv(index=False)


def _resolve_first_existing_file(campaign_dir: str, candidate_names: list[str]) -> Optional[str]:
    for name in candidate_names:
        path = os.path.join(campaign_dir, name)
        if os.path.exists(path):
            return path
    return None


def infer_data_file_type(filename: str) -> Optional[str]:
    """
    Infer upload role from filename convention.
    Returns one of: media_metrics, brand_lift, campaign_brief, or None.
    """
    name = os.path.basename(filename).lower()
    stem, ext = os.path.splitext(name)

    if ext not in [".xlsx", ".csv", ".txt"]:
        return None

    if ext in [".xlsx", ".csv"]:
        if ("media" in stem and ("metric" in stem or "performance" in stem)) or stem.startswith("media_"):
            return "media_metrics"
        if ("brand" in stem and "lift" in stem) or "brandlift" in stem:
            return "brand_lift"

    if ext == ".txt":
        if "brief" in stem or "campaign_brief" in stem or "learning_agenda" in stem:
            return "campaign_brief"

    return None


def validate_spark_filename_taxonomy(filename: str) -> tuple[bool, str]:
    """
    Validate Spark naming taxonomy from filename stem.

    Accepted stems:
    - Enterprise/non-campaign:
      [INT|EXT]_Year_ENT_Non-campaign Work_Descriptor
    - Campaign-related:
      [INT|EXT]_Year_BU_Brand_Campaign_PlanningPhase_Market_Descriptor
    """
    stem = os.path.splitext(os.path.basename(filename))[0]
    parts = stem.split("_")

    if len(parts) < 5:
        return False, "Not enough underscore-separated segments."

    if parts[0] not in ["[INT]", "[EXT]"]:
        return False, "First segment must be [INT] or [EXT]."

    if not re.fullmatch(r"\d{4}", parts[1] or ""):
        return False, "Second segment must be 4-digit year."

    if len(parts) >= 5 and parts[2] == "ENT" and parts[3].lower() == "non-campaign work":
        if len(parts) < 5:
            return False, "Enterprise format missing descriptor segment."
        return True, "enterprise_non_campaign"

    if len(parts) >= 8:
        # [INT|EXT]_Year_BU_Brand_Campaign_PlanningPhase_Market_Descriptor
        return True, "campaign_related"

    return False, "Does not match enterprise or campaign-related Spark taxonomy."


def load_data(campaign_name: str) -> dict:
    campaign_dir = os.path.join(DRIVE_SIM_ROOT, campaign_name)
    media_path = _resolve_first_existing_file(campaign_dir, ["media_metrics.xlsx", "media_metrics.csv"])
    brand_lift_path = _resolve_first_existing_file(campaign_dir, ["brand_lift.xlsx", "brand_lift.csv"])
    brief_path = os.path.join(campaign_dir, "campaign_brief.txt")

    missing = []
    if media_path is None:
        missing.append("media_metrics.xlsx|media_metrics.csv")
    if brand_lift_path is None:
        missing.append("brand_lift.xlsx|brand_lift.csv")
    if not os.path.exists(brief_path):
        missing.append("campaign_brief.txt")
    if missing:
        raise FileNotFoundError(
            f"Missing campaign files for '{campaign_name}': {missing}. "
            "Create files under drive_sim/<campaign_name>/ or use sample generation."
        )

    if media_path.lower().endswith(".csv"):
        media_df = pd.read_csv(media_path)
    else:
        media_df = pd.read_excel(media_path)

    if brand_lift_path.lower().endswith(".csv"):
        brand_lift_df = pd.read_csv(brand_lift_path)
    else:
        brand_lift_df = pd.read_excel(brand_lift_path)
    with open(brief_path, "r", encoding="utf-8") as file_obj:
        brief_txt = file_obj.read()

    return {
        "campaign_name": campaign_name,
        "media_metrics": media_df,
        "brand_lift": brand_lift_df,
        "campaign_brief": brief_txt,
        "paths": {
            "media_metrics": media_path,
            "brand_lift": brand_lift_path,
            "campaign_brief": brief_path,
        },
    }


def save_campaign_inputs(
    campaign_name: str,
    media_metrics_path: Optional[str] = None,
    brand_lift_path: Optional[str] = None,
    campaign_brief_path: Optional[str] = None,
) -> None:
    campaign_dir = os.path.join(DRIVE_SIM_ROOT, campaign_name)
    os.makedirs(campaign_dir, exist_ok=True)

    if media_metrics_path:
        ext = os.path.splitext(media_metrics_path)[1].lower()
        if ext not in [".xlsx", ".csv"]:
            raise ValueError("media_metrics file must be .xlsx or .csv")
        shutil.copy(media_metrics_path, os.path.join(campaign_dir, f"media_metrics{ext}"))

    if brand_lift_path:
        ext = os.path.splitext(brand_lift_path)[1].lower()
        if ext not in [".xlsx", ".csv"]:
            raise ValueError("brand_lift file must be .xlsx or .csv")
        shutil.copy(brand_lift_path, os.path.join(campaign_dir, f"brand_lift{ext}"))

    if campaign_brief_path:
        if not campaign_brief_path.lower().endswith(".txt"):
            raise ValueError("campaign_brief file must be .txt")
        shutil.copy(campaign_brief_path, os.path.join(campaign_dir, "campaign_brief.txt"))


def extract_learning_agenda(brief_text: str) -> str:
    lines = [ln.strip() for ln in brief_text.splitlines() if ln.strip()]
    agenda_lines = [ln for ln in lines if re.match(r"^\d+\)", ln)]
    return "\n".join(agenda_lines) if agenda_lines else "No explicit learning agenda found."


def parse_campaign_summary_from_brief(brief_text: str) -> Dict[str, str]:
    wanted = {
        "flight_dates": "Flight dates",
        "budget": "Budget",
        "audience": "Audience",
        "objective": "Objective",
        "strategy": "Strategy",
        "partners": "Partners",
        "kpis": "KPIs",
    }
    result = {key: "" for key in wanted}
    for line in brief_text.splitlines():
        if ":" not in line:
            continue
        key, value = [x.strip() for x in line.split(":", 1)]
        for out_key, src_key in wanted.items():
            if key.lower() == src_key.lower():
                result[out_key] = value
    return result


def build_rag_prompt(data: dict) -> str:
    brief = data["campaign_brief"]
    media_summary = summarize_dataframe(data["media_metrics"])
    brand_summary = summarize_dataframe(data["brand_lift"])
    learning_agenda = extract_learning_agenda(brief)

    return f"""
You are a senior marketing analyst. Use the campaign brief and data below to produce insights.

Campaign Brief:
{brief}

Media Performance Summary (CSV):
{media_summary}

Brand Lift Summary (CSV):
{brand_summary}

Learning Agenda Questions:
{learning_agenda}

Return STRICT JSON only, with this schema:
{{
  "campaign_summary": {{
    "flight_dates": "string",
    "budget": "string",
    "audience": "string",
    "objective": "string",
    "strategy": "string",
    "partners": "string",
    "kpis": "string"
  }},
  "executive_summary": [
    "point 1",
    "point 2",
    "point 3"
  ],
  "supporting_insights": [
    {{
      "takeaway": "matches executive summary point",
      "insight_and_brand_implication": "detailed paragraph"
    }}
  ]
}}
""".strip()


def mock_llm_response(data: dict) -> dict:
    media_df = data["media_metrics"]
    brand_df = data["brand_lift"]
    brief = data["campaign_brief"]
    summary = parse_campaign_summary_from_brief(brief)

    channel_perf = media_df.groupby("channel", as_index=False)["ctr"].mean().sort_values("ctr", ascending=False)
    top_channel = channel_perf.iloc[0]["channel"] if not channel_perf.empty else "N/A"
    top_channel_ctr = float(channel_perf.iloc[0]["ctr"]) if not channel_perf.empty else 0.0

    audience_perf = brand_df.sort_values("awareness_lift_pct", ascending=False)
    top_aud = audience_perf.iloc[0]["audience"] if not audience_perf.empty else "N/A"
    top_lift = float(audience_perf.iloc[0]["awareness_lift_pct"]) if not audience_perf.empty else 0.0

    spend_total = float(media_df["spend"].sum()) if "spend" in media_df.columns else 0.0

    return {
        "campaign_summary": summary,
        "executive_summary": [
            f"{top_channel} delivered the strongest average CTR at {top_channel_ctr:.2f}%.",
            f"Audience {top_aud} showed the strongest awareness lift at {top_lift:.1f}%.",
            f"Total observed spend reached ${spend_total:,.0f}, indicating headroom for audience reallocation.",
        ],
        "supporting_insights": [
            {
                "takeaway": f"{top_channel} delivered the strongest average CTR at {top_channel_ctr:.2f}%.",
                "insight_and_brand_implication": (
                    f"The highest click efficiency came from {top_channel}, suggesting that its creative/message fit "
                    "was strongest for this flight. Brand implication: prioritize this channel for scale while "
                    "porting successful creatives to lower-performing channels."
                ),
            },
            {
                "takeaway": f"Audience {top_aud} showed the strongest awareness lift at {top_lift:.1f}%.",
                "insight_and_brand_implication": (
                    f"Brand lift was concentrated in {top_aud}, indicating stronger resonance in this cohort. "
                    "Brand implication: protect investment in this audience while testing adjacent lookalikes "
                    "to extend reach without diluting lift."
                ),
            },
            {
                "takeaway": f"Total observed spend reached ${spend_total:,.0f}, indicating headroom for audience reallocation.",
                "insight_and_brand_implication": (
                    "Spend pacing supports reallocation toward combinations with proven efficiency and lift. "
                    "Brand implication: implement weekly optimization rules tied to CTR and lift thresholds."
                ),
            },
        ],
    }


def call_rag_for_insights(data: dict) -> dict:
    prompt = build_rag_prompt(data)
    api_key = os.getenv("GEMINI_API_KEY")

    if genai is not None and api_key:
        try:
            client = genai.Client(api_key=api_key)
            response = client.models.generate_content(
                model="gemini-1.5-flash",
                contents=prompt,
            )
            raw = (response.text or "").strip()
            parsed = json.loads(raw)
            if "campaign_summary" in parsed and "executive_summary" in parsed and "supporting_insights" in parsed:
                return parsed
        except Exception as err:
            print(f"[WARN] Gemini call failed; using mock insights. Reason: {err}")

    return mock_llm_response(data)


def generate_visualization(data: pd.DataFrame, metric: str) -> str:
    """
    Explicit graph selection rules:
    1) If a date/time column exists and metric exists -> line chart (time-series).
    2) Else if categorical column + metric exists -> bar chart by best categorical split.
    3) Else if metric exists numeric -> histogram.
    4) Else fallback to first numeric metric with histogram.
    """
    if data.empty:
        raise ValueError("Cannot visualize empty dataframe.")

    # Lazy imports keep CLI startup fast before user input prompts.
    import matplotlib.pyplot as plt
    import seaborn as sns

    df = data.copy()
    sns.set_theme(style="whitegrid")
    plt.figure(figsize=(10, 6), dpi=150)

    time_col: Optional[str] = None
    for col in df.columns:
        if "date" in col.lower() or "week" in col.lower() or "month" in col.lower():
            time_col = col
            break
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            time_col = col
            break

    if time_col and metric in df.columns:
        try:
            df[time_col] = pd.to_datetime(df[time_col])
        except Exception:
            pass
        grouped = df.groupby(time_col, as_index=False)[metric].mean().sort_values(time_col)
        sns.lineplot(data=grouped, x=time_col, y=metric, marker="o")
        plt.title(f"{metric} Trend Over Time")
        plt.xticks(rotation=30, ha="right")
        chart_type = "line"
    elif metric in df.columns:
        categorical_candidates = [
            c
            for c in df.columns
            if c != metric
            and (
                pd.api.types.is_object_dtype(df[c])
                or pd.api.types.is_string_dtype(df[c])
                or pd.api.types.is_categorical_dtype(df[c])
            )
        ]
        if categorical_candidates:
            cat_col = categorical_candidates[0]
            grouped = df.groupby(cat_col, as_index=False)[metric].mean().sort_values(metric, ascending=False)
            sns.barplot(data=grouped, x=cat_col, y=metric)
            plt.title(f"{metric} by {cat_col}")
            plt.xticks(rotation=25, ha="right")
            chart_type = "bar"
        else:
            sns.histplot(df[metric], kde=True)
            plt.title(f"Distribution of {metric}")
            chart_type = "hist"
    else:
        numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
        if not numeric_cols:
            raise ValueError("No numeric columns available for visualization.")
        fallback_metric = numeric_cols[0]
        sns.histplot(df[fallback_metric], kde=True)
        plt.title(f"Distribution of {fallback_metric}")
        metric = fallback_metric
        chart_type = "hist"

    plt.tight_layout()
    filename = f"{metric}_{chart_type}.png".replace(" ", "_").lower()
    out_path = os.path.join(CHART_ROOT, filename)
    plt.savefig(out_path, dpi=300)
    plt.close()
    return out_path


def _replace_text_placeholders(text: str, replacements: Dict[str, str]) -> str:
    out = text
    for key, value in replacements.items():
        out = out.replace(key, value)
    return out


def inject_content_into_pptx(template_path: str, output_path: str, insights: dict, image_paths: dict) -> None:
    shutil.copy(template_path, output_path)
    prs = Presentation(output_path)

    campaign_summary = insights.get("campaign_summary", {})
    executive_points = insights.get("executive_summary", [])
    supporting = insights.get("supporting_insights", [])
    supporting_txt = "\n\n".join([item.get("insight_and_brand_implication", "") for item in supporting])
    executive_txt = "\n".join([f"- {point}" for point in executive_points])

    text_replacements = {
        "[[EXECUTIVE_SUMMARY]]": executive_txt,
        "[[BUDGET]]": campaign_summary.get("budget", ""),
        "[[FLIGHT_DATES]]": campaign_summary.get("flight_dates", ""),
        "[[AUDIENCE]]": campaign_summary.get("audience", ""),
        "[[OBJECTIVE]]": campaign_summary.get("objective", ""),
        "[[STRATEGY]]": campaign_summary.get("strategy", ""),
        "[[PARTNERS]]": campaign_summary.get("partners", ""),
        "[[KPIS]]": campaign_summary.get("kpis", ""),
        "[[SUPPORTING_INSIGHTS]]": supporting_txt,
    }

    for slide in prs.slides:
        for shape in list(slide.shapes):
            if not shape.has_text_frame:
                continue
            current_text = shape.text_frame.text

            for img_placeholder, img_path in image_paths.items():
                if img_placeholder in current_text and os.path.exists(img_path):
                    left, top, width, height = shape.left, shape.top, shape.width, shape.height
                    shape.text_frame.clear()
                    slide.shapes.add_picture(img_path, left, top, width=width, height=height)

            updated = _replace_text_placeholders(shape.text_frame.text, text_replacements)
            if updated != shape.text_frame.text:
                shape.text_frame.text = updated

    prs.save(output_path)


def validate_draft(output_path: str, insights: dict, image_paths: dict) -> bool:
    # Check 1: File integrity.
    if not os.path.exists(output_path) or os.path.getsize(output_path) == 0:
        return False

    prs = Presentation(output_path)

    # Collect full text for checks 2 and 4.
    all_text = []
    picture_count = 0
    for slide in prs.slides:
        for shape in slide.shapes:
            if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                picture_count += 1
            if shape.has_text_frame:
                all_text.append(shape.text_frame.text or "")
    merged_text = "\n".join(all_text)

    # Check 2: executive summary text present.
    exec_points = insights.get("executive_summary", [])
    expected_fragment = exec_points[0] if exec_points else ""
    if expected_fragment and expected_fragment not in merged_text:
        return False
    if not expected_fragment and len(merged_text.strip()) == 0:
        return False

    # Check 3: image injection.
    if picture_count < 1:
        return False
    if not any(os.path.exists(path) for path in image_paths.values()):
        return False

    # Check 4: placeholder removal.
    placeholder_pattern = re.compile(r"\[\[[A-Z0-9_]+\]\]")
    if placeholder_pattern.search(merged_text):
        return False

    return True

def main(campaign_name: Optional[str] = None, template_input: Optional[str] = None) -> None:
    ensure_dirs()

    is_non_interactive = campaign_name is not None or template_input is not None

    if campaign_name is None:
        campaign_name = input("Enter Campaign Name (e.g., Q3_Brand_Awareness_Campaign): ").strip()
    else:
        campaign_name = campaign_name.strip()

    if template_input is None:
        if is_non_interactive:
            template_input = ""
        else:
            template_input = input("Enter path to PCA Template .pptx (leave blank for sample): ").strip()
    else:
        template_input = template_input.strip()

    if not campaign_name:
        raise ValueError("Campaign name cannot be empty.")

    if not template_input:
        template_input = os.path.join(PROJECT_ROOT, "PCA_TEMPLATE_SAMPLE.pptx")
        create_sample_template(template_input)

    if template_input.startswith("http://") or template_input.startswith("https://"):
        raise ValueError("URL template loading is not implemented in this PoC. Please provide local path.")

    if not os.path.exists(template_input):
        raise FileNotFoundError(f"Template path not found: {template_input}")

    create_sample_campaign_data(campaign_name)
    output_path = os.path.join(OUTPUT_ROOT, f"{campaign_name}_PCA_DRAFT.pptx")

    data = load_data(campaign_name)
    insights = call_rag_for_insights(data)

    media_df = data["media_metrics"]
    brand_df = data["brand_lift"]
    image_paths = {
        "[[CHART_CHANNEL_PERFORMANCE]]": generate_visualization(media_df, "ctr"),
        "[[CHART_AUDIENCE_PERFORMANCE]]": generate_visualization(brand_df, "awareness_lift_pct"),
    }

    inject_content_into_pptx(template_input, output_path, insights, image_paths)

    valid = validate_draft(output_path, insights, image_paths)
    if not valid:
        raise RuntimeError("Draft validation failed (quadruple check). Review placeholders/data mappings.")

    print("\nDraft generated successfully.")
    print(f"Output file: {output_path}")
    print(f"Charts folder: {CHART_ROOT}")
    print(f"Run timestamp: {datetime.now().isoformat(timespec='seconds')}")


def run_pipeline(campaign_name: str, template_input: Optional[str] = None) -> dict:
    ensure_dirs()

    campaign_name = campaign_name.strip()
    if not campaign_name:
        raise ValueError("Campaign name cannot be empty.")

    if not template_input:
        template_input = os.path.join(PROJECT_ROOT, "PCA_TEMPLATE_SAMPLE.pptx")
        create_sample_template(template_input)
    else:
        template_input = template_input.strip()

    if template_input.startswith("http://") or template_input.startswith("https://"):
        raise ValueError("URL template loading is not implemented in this PoC. Please provide local path.")
    if not os.path.exists(template_input):
        raise FileNotFoundError(f"Template path not found: {template_input}")

    output_path = os.path.join(OUTPUT_ROOT, f"{campaign_name}_PCA_DRAFT.pptx")
    data = load_data(campaign_name)
    insights = call_rag_for_insights(data)
    image_paths = {
        "[[CHART_CHANNEL_PERFORMANCE]]": generate_visualization(data["media_metrics"], "ctr"),
        "[[CHART_AUDIENCE_PERFORMANCE]]": generate_visualization(data["brand_lift"], "awareness_lift_pct"),
    }
    inject_content_into_pptx(template_input, output_path, insights, image_paths)
    is_valid = validate_draft(output_path, insights, image_paths)
    return {
        "output_path": output_path,
        "image_paths": image_paths,
        "insights": insights,
        "is_valid": is_valid,
    }


if __name__ == "__main__":
    main()
