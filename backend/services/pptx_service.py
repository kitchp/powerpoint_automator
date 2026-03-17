"""PowerPoint template creation, content injection, and validation.

Bug fix: image injection now removes the original placeholder text shape from
the slide's XML tree instead of just clearing it, eliminating ghost shapes.
"""

import os
import re
import shutil
from typing import Dict

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE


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

    os.makedirs(os.path.dirname(template_path) or ".", exist_ok=True)
    prs.save(template_path)


def _replace_text_placeholders(text: str, replacements: Dict[str, str]) -> str:
    out = text
    for key, value in replacements.items():
        out = out.replace(key, value)
    return out


def inject_content_into_pptx(
    template_path: str,
    output_path: str,
    insights: dict,
    image_paths: dict[str, str],
) -> None:
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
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
        shapes_to_remove = []
        for shape in list(slide.shapes):
            if not shape.has_text_frame:
                continue
            current_text = shape.text_frame.text

            for img_placeholder, img_path in image_paths.items():
                if img_placeholder in current_text and os.path.exists(img_path):
                    left, top, width, height = shape.left, shape.top, shape.width, shape.height
                    # FIX: remove the original shape entirely instead of just clearing it
                    shapes_to_remove.append(shape)
                    slide.shapes.add_picture(img_path, left, top, width=width, height=height)
                    break
            else:
                updated = _replace_text_placeholders(current_text, text_replacements)
                if updated != current_text:
                    shape.text_frame.text = updated

        for shape in shapes_to_remove:
            sp_tree = shape._element.getparent()
            sp_tree.remove(shape._element)

    prs.save(output_path)


def validate_draft(output_path: str, insights: dict, image_paths: dict[str, str]) -> bool:
    if not os.path.exists(output_path) or os.path.getsize(output_path) == 0:
        return False

    prs = Presentation(output_path)

    all_text: list[str] = []
    picture_count = 0
    for slide in prs.slides:
        for shape in slide.shapes:
            if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                picture_count += 1
            if shape.has_text_frame:
                all_text.append(shape.text_frame.text or "")
    merged_text = "\n".join(all_text)

    exec_points = insights.get("executive_summary", [])
    expected_fragment = exec_points[0] if exec_points else ""
    if expected_fragment and expected_fragment not in merged_text:
        return False
    if not expected_fragment and len(merged_text.strip()) == 0:
        return False

    if picture_count < 1:
        return False
    if not any(os.path.exists(path) for path in image_paths.values()):
        return False

    placeholder_pattern = re.compile(r"\[\[[A-Z0-9_]+\]\]")
    if placeholder_pattern.search(merged_text):
        return False

    return True
