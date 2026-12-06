from collections import Counter

import pandas as pd
import streamlit as st
from core.ui import render_sidebar

from core.validation import validate_documents


SEVERITY_OPTIONS = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"]
REVIEW_STATUS_OPTIONS = ["PENDING", "ACCEPTED", "REJECTED", "RESOLVED"]
MAX_TABLE_ROWS = 300


def _format_evidence_summary(obs) -> str:
    if not obs.evidence:
        return "No source reference"
    parts = []
    for ref in obs.evidence:
        loc = [ref.document_name]
        if ref.page_number is not None:
            loc.append(f"p.{ref.page_number}")
        if ref.table_reference:
            loc.append(ref.table_reference)
        if ref.sheet_name:
            loc.append(f"sheet '{ref.sheet_name}'")
        if ref.row_number is not None:
            loc.append(f"row {ref.row_number}")
        parts.append(" | ".join(loc))
    return "; ".join(parts)


render_sidebar()

st.title("Validation Centre")

documents = st.session_state.get("documents", [])

if not documents:
    st.info(
        "No extracted documents found in this session. "
        "Please upload and process DPR/BOQ documents on the **Upload** page first."
    )
    st.stop()

col_info, col_btn = st.columns([3, 1])
with col_info:
    st.caption(
        f"Loaded **{len(documents)}** document(s): "
        + ", ".join(f"{d.document_name} ({d.document_type})" for d in documents)
    )
with col_btn:
    run_clicked = st.button(
        "Run / Re-run Validation",
        type="primary",
        width="stretch",
    )

if run_clicked or "observations" not in st.session_state:
    try:
        with st.spinner("Running deterministic validation rules..."):
            st.session_state["observations"] = validate_documents(documents)
    except Exception as exc:
        st.error(f"Validation failed: {exc}")
        st.stop()

observations = st.session_state.get("observations", [])

st.divider()

if not observations:
    st.success("Validation completed with 0 observations.")
    st.stop()

severity_counts = Counter(o.severity for o in observations)
status_counts = Counter(o.review_status for o in observations)

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total Observations", len(observations))
k2.metric("Critical / High", severity_counts["CRITICAL"] + severity_counts["HIGH"])
k3.metric("Medium", severity_counts["MEDIUM"])
k4.metric("Pending Review", status_counts["PENDING"])
k5.metric("Reviewed", len(observations) - status_counts["PENDING"])

with st.expander("Observations Distribution (By Rule & Severity)", expanded=False):
    c_left, c_right = st.columns(2)
    with c_left:
        rule_df = pd.DataFrame(
            sorted(Counter(o.rule_id for o in observations).items()),
            columns=["Rule ID", "Count"],
        ).set_index("Rule ID")
        st.bar_chart(rule_df)
    with c_right:
        sev_df = pd.DataFrame(
            [(s, severity_counts[s]) for s in SEVERITY_OPTIONS if severity_counts[s] > 0],
            columns=["Severity", "Count"],
        ).set_index("Severity")
        st.bar_chart(sev_df)

st.subheader("Filter Observations")

preset = st.radio(
    "Quick Focus",
    [
        "All Observations",
        "High-Signal Findings (excl. VAL-002 missing cells)",
        "Critical & High Only",
        "Pending Review Only",
    ],
    horizontal=True,
)

available_severities = [s for s in SEVERITY_OPTIONS if any(o.severity == s for o in observations)]
available_categories = sorted({o.category for o in observations})
available_rules = sorted({o.rule_id for o in observations})
available_statuses = [s for s in REVIEW_STATUS_OPTIONS if any(o.review_status == s for o in observations)]

f1, f2, f3, f4 = st.columns(4)
with f1:
    selected_severities = st.multiselect("Severity", available_severities, default=available_severities)
with f2:
    selected_categories = st.multiselect("Category", available_categories, default=available_categories)
with f3:
    selected_rules = st.multiselect("Rule ID", available_rules, default=available_rules)
with f4:
    selected_statuses = st.multiselect("Review Status", available_statuses, default=available_statuses)

search_query = st.text_input(
    "Search title or description",
    placeholder="e.g., chainage, project_length, BOQ item code...",
).strip().lower()

filtered_observations = [
    obs
    for obs in observations
    if obs.severity in selected_severities
    and obs.category in selected_categories
    and obs.rule_id in selected_rules
    and obs.review_status in selected_statuses
    and (preset != "High-Signal Findings (excl. VAL-002 missing cells)" or obs.rule_id != "VAL-002")
    and (preset != "Critical & High Only" or obs.severity in {"CRITICAL", "HIGH"})
    and (preset != "Pending Review Only" or obs.review_status == "PENDING")
    and (
        not search_query
        or search_query in obs.title.lower()
        or search_query in obs.description.lower()
        or search_query in obs.rule_id.lower()
    )
]

st.caption(
    f"Showing **{min(len(filtered_observations), MAX_TABLE_ROWS)}** of **{len(filtered_observations)}** "
    f"matching observations (total: {len(observations)})."
)

if filtered_observations:
    rows = []
    for obs in filtered_observations[:MAX_TABLE_ROWS]:
        row_dict = obs.to_dict()
        row_dict["evidence_summary"] = _format_evidence_summary(obs)
        row_dict["expected_value"] = "" if obs.expected_value is None else str(obs.expected_value)
        row_dict["actual_value"] = "" if obs.actual_value is None else str(obs.actual_value)
        rows.append(row_dict)

    df = pd.DataFrame(rows)
    display_cols = [
        "rule_id",
        "severity",
        "category",
        "title",
        "review_status",
        "expected_value",
        "actual_value",
        "difference",
        "evidence_summary",
    ]
    st.dataframe(
        df[[c for c in display_cols if c in df.columns]],
        width="stretch",
        hide_index=True,
    )
else:
    st.warning("No observations match the selected filters.")
    st.stop()

st.divider()
st.subheader("Evidence Viewer & Human Review")

selectable = filtered_observations[:MAX_TABLE_ROWS]
obs_labels = [
    f"[{idx + 1}] {obs.rule_id} ({obs.severity}) - {obs.title} [{obs.review_status}]"
    for idx, obs in enumerate(selectable)
]

selected_idx = st.selectbox(
    "Select an observation to inspect evidence and update review status",
    options=list(range(len(selectable))),
    format_func=lambda i: obs_labels[i],
)

selected_obs = selectable[selected_idx]

left_col, right_col = st.columns([3, 2])

with left_col:
    st.markdown(f"**Rule:** `{selected_obs.rule_id}` | **Category:** `{selected_obs.category}` | **Severity:** `{selected_obs.severity}`")
    st.write(selected_obs.description)

    if selected_obs.expected_value is not None or selected_obs.actual_value is not None:
        m1, m2, m3 = st.columns(3)
        m1.metric("Expected", str(selected_obs.expected_value))
        m2.metric("Actual", str(selected_obs.actual_value))
        m3.metric("Difference", str(selected_obs.difference) if selected_obs.difference is not None else "—")

    if selected_obs.standard_reference:
        st.caption(f"Standard Reference: {selected_obs.standard_reference}")

    st.markdown("**Supporting Source Evidence**")
    if not selected_obs.evidence:
        st.caption("No evidence references attached.")
    else:
        for ref in selected_obs.evidence:
            with st.container(border=True):
                loc_parts = [f"**Document:** {ref.document_name}"]
                if ref.page_number is not None:
                    loc_parts.append(f"**Page:** {ref.page_number}")
                if ref.table_reference:
                    loc_parts.append(f"**Table:** {ref.table_reference}")
                if ref.sheet_name:
                    loc_parts.append(f"**Sheet:** {ref.sheet_name}")
                if ref.row_number is not None:
                    loc_parts.append(f"**Row:** {ref.row_number}")
                st.markdown(" | ".join(loc_parts))
                if ref.excerpt:
                    st.code(ref.excerpt, language=None)

with right_col:
    with st.form(key=f"review_form_{selected_obs.observation_id}"):
        st.markdown("**Human Review Decision**")
        new_status = st.selectbox(
            "Review Status",
            REVIEW_STATUS_OPTIONS,
            index=REVIEW_STATUS_OPTIONS.index(selected_obs.review_status)
            if selected_obs.review_status in REVIEW_STATUS_OPTIONS
            else 0,
        )
        new_remarks = st.text_area(
            "Reviewer Remarks",
            value=selected_obs.remarks or "",
            placeholder="Add verification notes or justification...",
            height=120,
        )
        submitted = st.form_submit_button("Save Review Decision", type="primary", width="stretch")

        if submitted:
            selected_obs.review_status = new_status
            selected_obs.remarks = new_remarks
            st.success(f"Updated status to {new_status}.")
            st.rerun()
