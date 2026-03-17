"""RAG prompt construction and LLM calling.

Bug fix: json.loads now wrapped in try/except so malformed Gemini output
falls back to the mock instead of crashing.
"""

import json
import os
import re
from typing import Dict

import pandas as pd

try:
    from google import genai
except ImportError:
    genai = None

from backend import config


def summarize_dataframe(df: pd.DataFrame, max_rows: int = 8) -> str:
    if df.empty:
        return "No rows available."
    return df.head(max_rows).to_csv(index=False)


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

    return f"""You are a senior marketing analyst. Use the campaign brief and data below to produce insights.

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
}}"""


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
    """Call Gemini for structured insights, falling back to mock on any failure."""
    prompt = build_rag_prompt(data)
    api_key = config.GEMINI_API_KEY

    if genai is not None and api_key:
        try:
            client = genai.Client(api_key=api_key)
            response = client.models.generate_content(
                model=config.GEMINI_MODEL,
                contents=prompt,
            )
            raw = (response.text or "").strip()
            parsed = json.loads(raw)
            if "campaign_summary" in parsed and "executive_summary" in parsed and "supporting_insights" in parsed:
                return parsed
        except (json.JSONDecodeError, Exception) as err:
            import logging
            logging.warning("Gemini call failed; using mock insights. Reason: %s", err)

    return mock_llm_response(data)
