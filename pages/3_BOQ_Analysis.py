import pandas as pd
import streamlit as st
from core.ui import render_sidebar

from core.validation import validate_documents


BOQ_RULE_IDS = {"VAL-002", "VAL-003", "VAL-004", "VAL-005", "VAL-008", "VAL-009"}


render_sidebar()

st.title("BOQ Analysis")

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
boq_observations = [o for o in observations if o.rule_id in BOQ_RULE_IDS]

all_items = []
for doc in documents:
    for item in doc.boq_items:
        calculated = (
            round(item.quantity * item.rate, 2)
            if item.quantity is not None and item.rate is not None
            else None
        )
        diff = (
            round(item.amount - calculated, 2)
            if item.amount is not None and calculated is not None
            else None
        )
        source_loc = item.source.sheet_name or item.source.table_reference or "Unknown"
        all_items.append(
            {
                "Document": doc.document_name,
                "Source": source_loc,
                "Row": item.source.row_number,
                "Item Code": item.item_code,
                "Description": item.description,
                "Unit": item.unit or "",
                "Quantity": item.quantity,
                "Rate": item.rate,
                "Stated Amount": item.amount,
                "Calculated (Q*R)": calculated,
                "Difference": diff,
            }
        )

if not all_items:
    st.warning("No BOQ line items were extracted from the uploaded documents.")
    st.stop()

df_boq = pd.DataFrame(all_items)

stated_sum = df_boq["Stated Amount"].dropna().sum()
val004_count = sum(1 for o in boq_observations if o.rule_id == "VAL-004")
val003_count = sum(1 for o in boq_observations if o.rule_id == "VAL-003")

k1, k2, k3, k4 = st.columns(4)
k1.metric("BOQ Line Items", len(df_boq))
k2.metric("Stated Amount Sum (INR)", f"{stated_sum:,.2f}")
k3.metric("Arithmetic Mismatches (VAL-004)", val004_count)
k4.metric("Potential Duplicates (VAL-003)", val003_count)

st.subheader("Extracted BOQ Line Items")

f1, f2, f3 = st.columns([2, 2, 2])
with f1:
    doc_options = sorted(df_boq["Document"].unique().tolist())
    selected_docs = st.multiselect("Document", doc_options, default=doc_options)
with f2:
    source_options = sorted(
        df_boq[df_boq["Document"].isin(selected_docs)]["Source"].unique().tolist()
    )
    selected_sources = st.multiselect("Sheet / Table", source_options, default=source_options)
with f3:
    search_text = st.text_input("Search item code or description").strip().lower()

filtered_df = df_boq[
    df_boq["Document"].isin(selected_docs) & df_boq["Source"].isin(selected_sources)
]
if search_text:
    filtered_df = filtered_df[
        filtered_df["Item Code"].astype(str).str.lower().str.contains(search_text, na=False)
        | filtered_df["Description"].astype(str).str.lower().str.contains(search_text, na=False)
    ]

st.caption(
    f"Showing **{len(filtered_df)}** of **{len(df_boq)}** items | "
    f"Filtered Stated Sum: **INR {filtered_df['Stated Amount'].dropna().sum():,.2f}** | "
    f"Filtered Calculated Sum: **INR {filtered_df['Calculated (Q*R)'].dropna().sum():,.2f}**"
)

st.dataframe(filtered_df, width="stretch", hide_index=True)

st.divider()
st.subheader("BOQ Validation Findings & Totals Summary")

boq_totals = [
    {
        "Document": doc.document_name,
        "Section / Sheet": fact.metadata.get("section_id", "PROJECT"),
        "Stated Total": fact.value,
        "Unit": fact.unit or "INR",
        "Page / Row": fact.source.row_number or fact.source.page_number or "",
        "Excerpt": fact.source.excerpt or "",
    }
    for doc in documents
    for fact in doc.facts
    if fact.field_name == "boq_total"
]

if boq_totals:
    st.markdown("**Extracted BOQ Totals**")
    st.dataframe(pd.DataFrame(boq_totals), width="stretch", hide_index=True)

if boq_observations:
    st.markdown(f"**BOQ Observations ({len(boq_observations)})**")
    rule_filter = st.multiselect(
        "Filter BOQ Rules",
        sorted({o.rule_id for o in boq_observations}),
        default=sorted({o.rule_id for o in boq_observations}),
    )
    obs_rows = [
        {
            "Rule": o.rule_id,
            "Severity": o.severity,
            "Title": o.title,
            "Description": o.description,
            "Expected": "" if o.expected_value is None else str(o.expected_value),
            "Actual": "" if o.actual_value is None else str(o.actual_value),
            "Difference": o.difference,
            "Status": o.review_status,
        }
        for o in boq_observations
        if o.rule_id in rule_filter
    ]
    st.dataframe(pd.DataFrame(obs_rows), width="stretch", hide_index=True)
else:
    st.success("No BOQ validation issues detected.")
