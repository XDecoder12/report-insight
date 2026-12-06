import streamlit as st
from core.ui import render_sidebar

from core.extraction import extract_document
from core.normalization import normalize_documents


DOCUMENT_TYPES = [
    "DPR",
    "BOQ",
    "TECHNICAL_SCHEDULE",
    "DRAWING",
    "ESTIMATE",
    "SPECIFICATION",
    "OTHER",
]


def _default_document_type(filename: str) -> str:
    lowered = filename.lower()
    if lowered.endswith((".xlsx", ".xlsm")):
        return "BOQ"
    if "schedule" in lowered:
        return "TECHNICAL_SCHEDULE"
    if "drawing" in lowered or "tcs" in lowered or "plan & profile" in lowered:
        return "DRAWING"
    if "estimate" in lowered:
        return "ESTIMATE"
    return "DPR"


render_sidebar()

st.title("Document Upload")

st.markdown(
    """
    Upload highway DPR documents, BOQs, technical schedules, and drawings.
    The system extracts their contents and normalizes facts and BOQ items
    into the shared schema for validation.
    """
)

st.divider()

uploaded_files = st.file_uploader(
    "Select documents to upload",
    type=["pdf", "xlsx", "xlsm"],
    accept_multiple_files=True,
    help="Supported formats: PDF, XLSX, and XLSM (up to Streamlit's configured upload limit).",
)

document_types: dict[int, str] = {}

if uploaded_files:
    st.subheader("Document Classification")

    for index, uploaded_file in enumerate(uploaded_files):
        default_type = _default_document_type(uploaded_file.name)

        with st.container(border=True):
            col1, col2 = st.columns([2, 1])

            with col1:
                st.write(f"**{uploaded_file.name}**")
                st.caption(f"Size: {uploaded_file.size / 1024:.2f} KB")

            with col2:
                document_types[index] = st.selectbox(
                    "Document type",
                    DOCUMENT_TYPES,
                    index=DOCUMENT_TYPES.index(default_type),
                    key=f"document_type_{index}_{uploaded_file.name}",
                )

    if st.button(
        "Extract and Process Documents",
        type="primary",
        width="stretch",
    ):
        processed_documents = []
        processing_errors = []

        with st.spinner("Extracting and normalizing documents..."):
            for index, uploaded_file in enumerate(uploaded_files):
                try:
                    document = extract_document(
                        file_bytes=uploaded_file.getvalue(),
                        filename=uploaded_file.name,
                        document_type=document_types[index],
                    )
                    normalize_documents([document])
                    processed_documents.append(document)
                except Exception as exc:
                    processing_errors.append(
                        {"filename": uploaded_file.name, "error": str(exc)}
                    )

        st.session_state["documents"] = processed_documents
        st.session_state["processing_errors"] = processing_errors
        st.session_state.pop("observations", None)
        st.success(f"Processed {len(processed_documents)} document(s). Ready for Validation.")


documents = st.session_state.get("documents", [])
processing_errors = st.session_state.get("processing_errors", [])

if documents or processing_errors:
    st.divider()
    st.header("Processing Summary")

    total_pages = sum(
        sum(1 for c in doc.text_chunks if c.get("source_type") == "PDF_TEXT")
        for doc in documents
    )
    total_facts = sum(len(doc.facts) for doc in documents)
    total_boq_items = sum(len(doc.boq_items) for doc in documents)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Documents", len(documents))
    col2.metric("PDF Pages", total_pages)
    col3.metric("Extracted Facts", total_facts)
    col4.metric("BOQ Items", total_boq_items)

    st.subheader("Document Details")

    for document in documents:
        with st.expander(
            f"{document.document_name} | {document.document_type} | "
            f"{len(document.facts)} facts, {len(document.boq_items)} BOQ items",
            expanded=False,
        ):
            st.write(f"**Schema Version:** {document.schema_version}")

            source_counts: dict[str, int] = {}
            for chunk in document.text_chunks:
                source_type = chunk.get("source_type", "UNKNOWN")
                source_counts[source_type] = source_counts.get(source_type, 0) + 1

            if source_counts:
                st.write("**Extracted Chunks**")
                st.json(source_counts)

            if document.facts:
                st.write("**Extracted Facts**")
                fact_rows = [
                    {
                        "Field": f.field_name,
                        "Value": str(f.value),
                        "Unit": f.unit or "",
                        "Category": f.category,
                        "Page": f.source.page_number or "",
                        "Excerpt": (f.source.excerpt or "")[:100],
                    }
                    for f in document.facts
                ]
                st.dataframe(fact_rows, width="stretch", hide_index=True)

            if document.boq_items:
                st.write(f"**Normalized BOQ Items ({len(document.boq_items)})**")
                boq_data = [
                    {
                        "Item Code": item.item_code,
                        "Description": item.description,
                        "Unit": item.unit or "",
                        "Quantity": item.quantity,
                        "Rate": item.rate,
                        "Amount": item.amount,
                        "Source": (
                            item.source.table_reference
                            or item.source.sheet_name
                            or "Unknown"
                        ),
                    }
                    for item in document.boq_items[:200]
                ]
                st.dataframe(boq_data, width="stretch", hide_index=True)
                if len(document.boq_items) > 200:
                    st.caption(f"Showing first 200 of {len(document.boq_items)} BOQ items.")

            text_chunks = [
                chunk
                for chunk in document.text_chunks
                if chunk.get("source_type") == "PDF_TEXT"
            ]
            if text_chunks:
                with st.expander("Extracted PDF Text Preview"):
                    for chunk in text_chunks[:3]:
                        st.caption(f"Page {chunk.get('page_number')}")
                        st.text((chunk.get("text") or "")[:2000])

            if document.extraction_warnings:
                st.warning("Extraction Warnings")
                for warning in document.extraction_warnings[:15]:
                    st.write(f"- {warning}")

    if processing_errors:
        st.subheader("Processing Errors")
        for error in processing_errors:
            st.error(f"{error['filename']}: {error['error']}")
