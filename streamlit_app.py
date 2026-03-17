import os
import shutil
import sys
import tempfile
from typing import Dict

import streamlit as st

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from pca_generator.core import (
    create_sample_campaign_data,
    infer_data_file_type,
    run_pipeline,
    save_campaign_inputs,
    validate_spark_filename_taxonomy,
)


def _persist_uploaded_file(uploaded_file, target_path: str) -> str:
    with open(target_path, "wb") as file_obj:
        file_obj.write(uploaded_file.getbuffer())
    return target_path


def _classify_bulk_files(uploaded_files) -> tuple[Dict[str, object], list[str], list[str], list[str]]:
    classified: Dict[str, object] = {}
    unrecognized: list[str] = []
    duplicate_roles: list[str] = []
    taxonomy_errors: list[str] = []

    for uploaded in uploaded_files:
        is_valid_name, reason = validate_spark_filename_taxonomy(uploaded.name)
        if not is_valid_name:
            taxonomy_errors.append(f"{uploaded.name} ({reason})")
            continue

        role = infer_data_file_type(uploaded.name)
        if role is None:
            unrecognized.append(uploaded.name)
            continue
        if role in classified:
            duplicate_roles.append(role)
        classified[role] = uploaded

    return classified, unrecognized, duplicate_roles, taxonomy_errors


st.set_page_config(page_title="Meta PCA Draft Generator", layout="wide")
st.title("Automated Meta PCA Draft Generator")
st.caption("Two-camp upload flow: template in Camp 1, bulk data in Camp 2.")

campaign_name = st.text_input("Campaign Name", value="Q3_Brand_Awareness_Campaign")

st.subheader("Camp 1: PowerPoint Template")
template_file = st.file_uploader("Upload Template (.pptx)", type=["pptx"])

st.subheader("Camp 2: Data Upload (Bulk)")
bulk_files = st.file_uploader(
    "Upload campaign data files in one batch (.xlsx/.csv/.txt)",
    type=["xlsx", "csv", "txt"],
    accept_multiple_files=True,
)

with st.expander("Bulk naming convention"):
    st.markdown(
        "- Spark taxonomy is required for every file name stem.\n"
        "- Enterprise/non-campaign format:\n"
        "  - `[INT|EXT]_Year_ENT_Non-campaign Work_Descriptor`\n"
        "- Campaign-related format:\n"
        "  - `[INT|EXT]_Year_BU_Brand_Campaign_PlanningPhase_Market_Descriptor`\n"
        "- File extension can be `.xlsx`, `.csv`, or `.txt`.\n"
        "- File type is inferred by filename keywords after taxonomy validation.\n"
        "- Required inferred types: `media_metrics`, `brand_lift`, `campaign_brief`.\n"
        "- Suggested naming examples:\n"
        "  - `[EXT]_2025_MR_BrandX_CampaignA_Phase2_Germany_media_metrics.csv`\n"
        "  - `[EXT]_2025_MR_BrandX_CampaignA_Phase2_Germany_brand_lift.xlsx`\n"
        "  - `[EXT]_2025_MR_BrandX_CampaignA_Phase2_Germany_campaign_brief.txt`\n"
        "- If no bulk data files are uploaded, sample data is generated.\n"
        "- Template upload is optional; sample template is used if omitted."
    )

if st.button("Generate PCA Draft", type="primary"):
    if not campaign_name.strip():
        st.error("Campaign name is required.")
    else:
        work_dir = tempfile.mkdtemp(prefix="pca_streamlit_")
        try:
            template_path = None
            if template_file is not None:
                template_path = _persist_uploaded_file(
                    template_file, os.path.join(work_dir, template_file.name)
                )

            if bulk_files:
                classified, unrecognized, duplicate_roles, taxonomy_errors = _classify_bulk_files(
                    bulk_files
                )

                if taxonomy_errors:
                    st.error(
                        "These files do not follow Spark naming taxonomy: "
                        + "; ".join(taxonomy_errors)
                    )
                    st.stop()

                if unrecognized:
                    st.error(
                        "These files were not recognized by naming convention: "
                        + ", ".join(unrecognized)
                    )
                    st.stop()

                if duplicate_roles:
                    st.warning(
                        "Multiple files mapped to the same type; last one used for: "
                        + ", ".join(sorted(set(duplicate_roles)))
                    )

                missing = [
                    role
                    for role in ["media_metrics", "brand_lift", "campaign_brief"]
                    if role not in classified
                ]
                if missing:
                    st.error(
                        "Missing required inferred types: "
                        + ", ".join(missing)
                        + ". Rename files to include clear type keywords."
                    )
                    st.stop()

                media_path = _persist_uploaded_file(
                    classified["media_metrics"],
                    os.path.join(work_dir, classified["media_metrics"].name),
                )
                brand_path = _persist_uploaded_file(
                    classified["brand_lift"],
                    os.path.join(work_dir, classified["brand_lift"].name),
                )
                brief_path = _persist_uploaded_file(
                    classified["campaign_brief"],
                    os.path.join(work_dir, classified["campaign_brief"].name),
                )

                save_campaign_inputs(
                    campaign_name=campaign_name.strip(),
                    media_metrics_path=media_path,
                    brand_lift_path=brand_path,
                    campaign_brief_path=brief_path,
                )
            else:
                create_sample_campaign_data(campaign_name.strip())

            with st.spinner("Generating insights, charts, and PowerPoint draft..."):
                result = run_pipeline(campaign_name=campaign_name.strip(), template_input=template_path)

            if not result["is_valid"]:
                st.error("Draft generated but validation failed. Check template placeholders and data schema.")
            else:
                st.success("Draft generated and validated.")

            st.write(f"Output file: `{result['output_path']}`")
            st.write("Charts:")
            for key, value in result["image_paths"].items():
                st.write(f"- `{key}` -> `{value}`")

            with open(result["output_path"], "rb") as file_obj:
                st.download_button(
                    label="Download Draft PPTX",
                    data=file_obj.read(),
                    file_name=os.path.basename(result["output_path"]),
                    mime="application/vnd.openxmlformats-officedocument.presentationml.presentation",
                )
        except Exception as err:
            st.exception(err)
        finally:
            shutil.rmtree(work_dir, ignore_errors=True)
