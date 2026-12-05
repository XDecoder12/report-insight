import streamlit as st

from core.extraction import extract_document
from core.normalization import normalize_documents


st.title("Document Upload")

st.markdown(
    """
    Upload highway DPR documents, BOQs and technical schedules.
    The system will extract their contents and convert supported
    BOQ tables into structured information.
    """
)

st.divider()


# --------------------------------------------------
# 1. DOCUMENT UPLOAD
# --------------------------------------------------

uploaded_files = st.file_uploader(
    "Select documents to upload",
    type=["pdf", "xlsx", "xlsm"],
    accept_multiple_files=True,
    help="Supported formats: PDF, XLSX and XLSM."
)


# --------------------------------------------------
# 2. DOCUMENT CLASSIFICATION
# --------------------------------------------------

document_types = {}

if uploaded_files:

    st.subheader("Document Classification")

    for index, uploaded_file in enumerate(uploaded_files):

        extension = uploaded_file.name.lower().split(".")[-1]

        default_type = (
            "BOQ"
            if extension in ["xlsx", "xlsm"]
            else "DPR"
        )

        with st.container(border=True):

            col1, col2 = st.columns([2, 1])

            with col1:
                st.write(f"**{uploaded_file.name}**")
                st.caption(
                    f"Size: {uploaded_file.size / 1024:.2f} KB"
                )

            with col2:

                document_types[uploaded_file.name + str(index)] = (
                    st.selectbox(
                        "Document type",
                        [
                            "DPR",
                            "BOQ",
                            "Technical Schedule",
                            "Drawing",
                            "Other"
                        ],
                        index=[
                            "DPR",
                            "BOQ",
                            "Technical Schedule",
                            "Drawing",
                            "Other"
                        ].index(default_type),
                        key=f"document_type_{index}"
                    )
                )


# --------------------------------------------------
# 3. PROCESS DOCUMENTS
# --------------------------------------------------

if uploaded_files:

    if st.button(
        "Extract and Process Documents",
        type="primary",
        use_container_width=True
    ):

        processed_documents = []
        processing_errors = []

        with st.spinner("Processing documents..."):

            for index, uploaded_file in enumerate(uploaded_files):

                try:

                    document_type = document_types[
                        uploaded_file.name + str(index)
                    ]

                    document = extract_document(
                        file_bytes=uploaded_file.getvalue(),
                        filename=uploaded_file.name,
                        document_type=document_type
                    )

                    normalize_documents([document])

                    processed_documents.append(document)

                except Exception as exc:

                    processing_errors.append(
                        {
                            "filename": uploaded_file.name,
                            "error": str(exc)
                        }
                    )

        st.session_state["processed_documents"] = (
            processed_documents
        )

        st.session_state["processing_errors"] = (
            processing_errors
        )

        st.success("Document processing completed.")


# --------------------------------------------------
# 4. DISPLAY PROCESSING RESULTS
# --------------------------------------------------

processed_documents = st.session_state.get(
    "processed_documents", []
)

processing_errors = st.session_state.get(
    "processing_errors", []
)


if processed_documents or processing_errors:

    st.divider()

    st.header("Processing Results")

    col1, col2, col3 = st.columns(3)

    total_chunks = sum(
        len(document.text_chunks)
        for document in processed_documents
    )

    total_boq_items = sum(
        len(document.boq_items)
        for document in processed_documents
    )

    with col1:
        st.metric(
            "Documents Processed",
            len(processed_documents)
        )

    with col2:
        st.metric(
            "Extracted Content Chunks",
            total_chunks
        )

    with col3:
        st.metric(
            "BOQ Items Identified",
            total_boq_items
        )

    # ----------------------------------------------
    # DOCUMENT DETAILS
    # ----------------------------------------------

    st.subheader("Document Details")

    for document in processed_documents:

        with st.expander(
            f"{document.document_name} | {document.document_type}",
            expanded=False
        ):

            st.write(
                f"**Document ID:** {document.document_id}"
            )

            st.write(
                f"**Schema Version:** {document.schema_version}"
            )

            st.write(
                f"**Extracted Facts:** {len(document.facts)}"
            )

            st.write(
                f"**BOQ Items:** {len(document.boq_items)}"
            )

            # Content source summary

            source_counts = {}

            for chunk in document.text_chunks:

                source_type = chunk.get(
                    "source_type",
                    "UNKNOWN"
                )

                source_counts[source_type] = (
                    source_counts.get(source_type, 0) + 1
                )

            if source_counts:

                st.write("**Extraction Summary**")

                st.json(source_counts)

            # BOQ information

            if document.boq_items:

                st.write("**Normalized BOQ Items**")

                boq_data = []

                for item in document.boq_items:

                    boq_data.append(
                        {
                            "Item Code": item.item_code,
                            "Description": item.description,
                            "Unit": item.unit,
                            "Quantity": item.quantity,
                            "Rate": item.rate,
                            "Amount": item.amount,
                            "Source": (
                                item.source.table_reference
                                or item.source.sheet_name
                                or "Unknown"
                            )
                        }
                    )

                st.dataframe(
                    boq_data,
                    use_container_width=True,
                    hide_index=True
                )

            # PDF text preview

            text_chunks = [
                chunk
                for chunk in document.text_chunks
                if chunk.get("source_type") == "PDF_TEXT"
            ]

            if text_chunks:

                with st.expander("Extracted PDF Text Preview"):

                    for chunk in text_chunks[:3]:

                        st.caption(
                            f"Page {chunk.get('page_number')}"
                        )

                        st.text(
                            chunk.get("content", "")[:3000]
                        )

            # Extraction warnings

            if document.extraction_warnings:

                st.warning("Extraction warnings")

                for warning in document.extraction_warnings:

                    st.write(f"- {warning}")

    # ----------------------------------------------
    # PROCESSING ERRORS
    # ----------------------------------------------

    if processing_errors:

        st.subheader("Processing Errors")

        for error in processing_errors:

            st.error(
                f"{error['filename']}: {error['error']}"
            )

    st.caption(
        "Note: Scanned PDF pages may require OCR. "
        "OCR integration is not yet implemented."
    )