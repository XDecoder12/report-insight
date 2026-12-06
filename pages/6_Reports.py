import pandas as pd
import streamlit as st
from core.ui import render_sidebar

from core.reporting import format_evidence, generate_pdf_report, observations_to_csv_bytes
from core.validation import validate_documents


render_sidebar()

st.title("Reports & Export")

documents = st.session_state.get("documents", [])

if not documents:
    st.info(
        "No extracted documents found in this session. "
        "Please upload and process documents on the **Upload** page first."
    )
    st.stop()

if "observations" not in st.session_state:
    st.session_state["observations"] = validate_documents(documents)

observations = st.session_state.get("observations", [])

st.markdown(
    "Export evidence-linked validation findings and human review decisions as **CSV** or **PDF**."
)

col1, col2, col3 = st.columns(3)
col1.metric("Documents", len(documents))
col2.metric("Total Observations", len(observations))
col3.metric(
    "Reviewed Observations",
    sum(1 for o in observations if o.review_status != "PENDING"),
)

st.divider()
st.subheader("Export Filters")

severities = sorted({o.severity for o in observations})
statuses = sorted({o.review_status for o in observations})
rule_ids = sorted({o.rule_id for o in observations})

f1, f2, f3 = st.columns(3)
with f1:
    selected_severities = st.multiselect("Include Severities", severities, default=severities)
with f2:
    selected_statuses = st.multiselect("Include Review Statuses", statuses, default=statuses)
with f3:
    selected_rules = st.multiselect("Include Rule IDs", rule_ids, default=rule_ids)

export_observations = [
    o for o in observations
    if o.severity in selected_severities
    and o.review_status in selected_statuses
    and o.rule_id in selected_rules
]

st.caption(f"Ready to export **{len(export_observations)}** observation(s).")

csv_bytes = observations_to_csv_bytes(export_observations)
pdf_bytes = generate_pdf_report(documents, export_observations)

d1, d2 = st.columns(2)
with d1:
    st.download_button(
        label="Download CSV Report",
        data=csv_bytes,
        file_name="dpr_validation_report.csv",
        mime="text/csv",
        type="primary",
        width="stretch",
    )
with d2:
    st.download_button(
        label="Download PDF Report",
        data=pdf_bytes,
        file_name="dpr_validation_report.pdf",
        mime="application/pdf",
        type="primary",
        width="stretch",
    )

if export_observations:
    st.divider()
    st.subheader("Report Preview (First 25 Rows)")
    preview_rows = [
        {
            "Rule ID": o.rule_id,
            "Severity": o.severity,
            "Title": o.title,
            "Status": o.review_status,
            "Remarks": o.remarks,
            "Evidence": format_evidence(o.evidence),
        }
        for o in export_observations[:25]
    ]
    st.dataframe(pd.DataFrame(preview_rows), width="stretch", hide_index=True)
