import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

import streamlit as st

st.set_page_config(
    page_title="DPR Pariksha",
    page_icon="🛣️",
    layout="wide",
)

documents = st.session_state.get("documents", [])
observations = st.session_state.get("observations", [])
boq_count = sum(len(doc.boq_items) for doc in documents)
reviewed_count = sum(1 for obs in observations if obs.review_status != "PENDING")

with st.sidebar:
    st.caption(
        f"**Session Status:** {len(documents)} doc(s) · "
        f"{len(observations)} observation(s)"
    )
    st.caption(
        "Deterministic prototype checks and local retrieval support human engineering review."
    )

# --------------------------------------------------
# HEADER
# --------------------------------------------------
st.title("🛣️ DPR Pariksha")
st.caption("NHAI Innovation Hackathon 8.0 · Extract. Verify. Validate.")
st.markdown(
    "An evidence-linked review portal for highway Detailed Project Reports (DPRs), "
    "technical schedules, Bills of Quantities (BOQs), and engineering drawings."
)

st.divider()

# --------------------------------------------------
# LIVE KPI CARDS
# --------------------------------------------------
st.subheader("Project Overview")
k1, k2, k3, k4 = st.columns(4)

with k1:
    with st.container(border=True):
        st.metric("Documents Uploaded", len(documents))
with k2:
    with st.container(border=True):
        st.metric("BOQ Items Extracted", boq_count)
with k3:
    with st.container(border=True):
        st.metric("Observations Found", len(observations))
with k4:
    with st.container(border=True):
        st.metric("Reviewed Observations", reviewed_count)

st.divider()

# --------------------------------------------------
# INTERACTIVE WORKFLOW CARDS
# --------------------------------------------------
st.subheader("Review Workflow")

WORKFLOW_STEPS = [
    (
        "1. Upload Documents",
        "Batch-upload PDF, XLSX, and XLSM files with automatic text, table, and OCR extraction.",
        "pages/1_Upload.py",
        "Open Upload",
    ),
    (
        "2. Validation Centre",
        "Run deterministic consistency checks, inspect page/row evidence, and record review decisions.",
        "pages/2_Validation.py",
        "Open Validation",
    ),
    (
        "3. BOQ Analysis",
        "Compare stated vs. calculated line amounts and review arithmetic mismatches or duplicates.",
        "pages/3_BOQ_Analysis.py",
        "Open BOQ Analysis",
    ),
    (
        "4. Drawing Analysis",
        "Preview drawing pages, extract dimensions/chainages, and cross-check against DPR facts.",
        "pages/4_Drawing_Analysis.py",
        "Open Drawing Analysis",
    ),
    (
        "5. AI Document Assistant",
        "Query uploaded documents using local FAISS + keyword hybrid search with source citations.",
        "pages/5_AI_Assistant.py",
        "Open AI Assistant",
    ),
    (
        "6. Reports & Export",
        "Download filtered CSV and multi-page PDF validation reports with full evidence trails.",
        "pages/6_Reports.py",
        "Open Reports",
    ),
]

for row_start in (0, 3):
    cols = st.columns(3)
    for col, (title, desc, page_path, btn_label) in zip(
        cols, WORKFLOW_STEPS[row_start : row_start + 3]
    ):
        with col:
            with st.container(border=True):
                st.markdown(f"**{title}**")
                st.caption(desc)
                st.page_link(page_path, label=btn_label, icon="➡️", use_container_width=True)
