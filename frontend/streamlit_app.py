"""Streamlit frontend -- pure API client with zero business logic.

All classification, validation, and generation happens server-side.
This file only handles UI widgets and HTTP calls to the backend.
"""

import os

import requests
import streamlit as st

API_BASE = os.getenv("PCA_API_BASE", "http://127.0.0.1:8000")

st.set_page_config(page_title="Meta PCA Draft Generator", layout="wide")
st.title("Automated Meta PCA Draft Generator")
st.caption("Upload your template and campaign data, then generate a PCA draft.")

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
        "- If no bulk data files are uploaded, sample data is generated.\n"
        "- Template upload is optional; sample template is used if omitted."
    )

if st.button("Generate PCA Draft", type="primary"):
    name = campaign_name.strip()
    if not name:
        st.error("Campaign name is required.")
        st.stop()

    use_sample_data = False

    if bulk_files:
        with st.spinner("Uploading and classifying files..."):
            upload_files = [("files", (f.name, f.getvalue(), f.type or "application/octet-stream")) for f in bulk_files]
            resp = requests.post(f"{API_BASE}/api/campaigns/{name}/files", files=upload_files)

        if resp.status_code == 422:
            detail = resp.json().get("detail", {})
            if isinstance(detail, dict):
                st.error(f"{detail.get('message', 'Validation error')}: {detail.get('errors') or detail.get('filenames') or detail.get('missing')}")
            else:
                st.error(str(detail))
            st.stop()
        elif resp.status_code != 200:
            st.error(f"Upload failed: {resp.text}")
            st.stop()

        upload_result = resp.json()
        if upload_result.get("warnings"):
            for w in upload_result["warnings"]:
                st.warning(w)
    else:
        use_sample_data = True

    with st.spinner("Generating insights, charts, and PowerPoint draft..."):
        params = {"use_sample_data": use_sample_data}
        resp = requests.post(f"{API_BASE}/api/campaigns/{name}/generate", params=params)

    if resp.status_code != 200:
        detail = resp.json().get("detail", resp.text)
        st.error(f"Generation failed: {detail}")
        st.stop()

    result = resp.json()

    if result["status"] == "invalid":
        st.error("Draft generated but validation failed. Check template placeholders and data schema.")
    else:
        st.success("Draft generated and validated.")

    st.write("Charts:")
    for key, value in result.get("image_paths", {}).items():
        st.write(f"- `{key}` -> `{value}`")

    with st.spinner("Downloading draft..."):
        draft_resp = requests.get(f"{API_BASE}/api/campaigns/{name}/draft")

    if draft_resp.status_code == 200:
        st.download_button(
            label="Download Draft PPTX",
            data=draft_resp.content,
            file_name=f"{name}_PCA_DRAFT.pptx",
            mime="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        )
    else:
        st.error("Could not retrieve draft for download.")
