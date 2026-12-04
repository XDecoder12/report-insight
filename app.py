import streamlit as st

st.set_page_config(
    page_title="DPR Insight AI",
    page_icon="🛣️",
    layout="wide"
)

st.title("🛣️ DPR Insight AI")

st.subheader("Extract. Verify. Validate.")

st.markdown(
    """
    **Intelligent Highway DPR Validation & Compliance System**

    An AI-assisted platform for reviewing highway Detailed Project Reports,
    identifying inconsistencies, and generating evidence-linked observations.
    """
)

st.divider()

st.header("Project Dashboard")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Documents Uploaded", "0")

with col2:
    st.metric("Validations Performed", "0")

with col3:
    st.metric("Observations Found", "0")

st.divider()

st.header("How the system works")

st.markdown(
    """
    1. Upload DPR documents, schedules, drawings and BOQs.
    2. Extract and normalize technical information.
    3. Run rule-based and cross-document validations.
    4. Review evidence-linked observations.
    5. Generate downloadable reports.
    """
)

st.info(
    "Prototype foundation is ready. Document processing and validation "
    "modules will be connected incrementally."
)