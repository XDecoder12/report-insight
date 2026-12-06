import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

import streamlit as st

st.set_page_config(
    page_title="DPR Insight AI",
    page_icon="🛣️",
    layout="wide",
)

st.title("🛣️ DPR Insight AI")
st.subheader("Extract. Verify. Validate.")

st.markdown(
    """
    **Intelligent Highway DPR Validation & Compliance System**

    An evidence-linked platform for reviewing highway Detailed Project Reports,
    identifying numerical and cross-document inconsistencies, and generating traceable reports.
    """
)

st.divider()
st.header("Project Dashboard")

documents = st.session_state.get("documents", [])
observations = st.session_state.get("observations", [])
boq_count = sum(len(doc.boq_items) for doc in documents)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Documents Uploaded", len(documents))
col2.metric("BOQ Items Extracted", boq_count)
col3.metric("Observations Found", len(observations))
col4.metric(
    "Reviewed Observations",
    sum(1 for obs in observations if obs.review_status != "PENDING"),
)

st.divider()
st.header("Workflow")
st.markdown(
    """
1. **Upload** DPR documents, technical schedules, drawings, and BOQ workbooks.
2. **Validation** runs deterministic checks and links every observation to source evidence.
3. **BOQ Analysis** inspects line-item arithmetic, duplicates, and totals.
4. **Drawing Analysis** previews drawing pages and extracted dimension/chainage callouts.
5. **AI Assistant** searches extracted document chunks with source citations.
6. **Reports** exports downloadable CSV and PDF validation reports.
    """
)
