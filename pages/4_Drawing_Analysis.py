import pandas as pd
import streamlit as st
from core.ui import render_sidebar

from core.validation import validate_documents
from core.vision import build_drawing_document, render_pdf_page_png


render_sidebar()

st.title("Drawing Analysis")

st.markdown(
    "Inspect highway drawing PDFs (e.g., Typical Cross Sections), run selective OCR on raster pages, "
    "extract geometric/technical parameters, and cross-check them against DPR & Schedule documents."
)
st.caption(
    "Note: Drawing parameters extracted from text layers or OCR are provisional evidence only "
    "and do not represent verified engineering geometry."
)

enable_ocr = st.checkbox(
    "Enable selective Tesseract OCR for raster/low-text drawing pages (up to 10 pages)",
    value=True,
)

uploaded_drawing = st.file_uploader(
    "Upload a drawing PDF to inspect (recommended: < 200 MB, e.g., NH 753B TCS)",
    type=["pdf"],
    accept_multiple_files=False,
)

if uploaded_drawing is not None:
    file_bytes = uploaded_drawing.getvalue()
    filename = uploaded_drawing.name

    cache_key = f"drawing_doc::{filename}::{len(file_bytes)}::{enable_ocr}"
    if cache_key not in st.session_state:
        with st.spinner(f"Analyzing drawing pages in {filename}..."):
            drawing_doc, pages_info = build_drawing_document(
                file_bytes, filename, enable_ocr=enable_ocr
            )
            st.session_state[cache_key] = (drawing_doc, pages_info)

    drawing_doc, pages_info = st.session_state[cache_key]
    drawing_pages = [p for p in pages_info if p["is_drawing_page"]]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Pages", len(pages_info))
    c2.metric("Drawing Pages", len(drawing_pages))
    c3.metric("OCR Pages Used", sum(1 for p in pages_info if p["source_mode"] == "OCR"))
    c4.metric("Extracted Facts", len(drawing_doc.facts))

    if drawing_doc.facts:
        st.subheader("Extracted Drawing Parameters")
        fact_rows = [
            {
                "Parameter": f.field_name,
                "Value": str(f.value),
                "Unit": f.unit or "",
                "Page": f.source.page_number,
                "Mode": f.metadata.get("source_mode", ""),
                "Confidence": f.confidence,
                "Excerpt": (f.source.excerpt or "")[:120],
            }
            for f in drawing_doc.facts
        ]
        st.dataframe(pd.DataFrame(fact_rows), width="stretch", hide_index=True)

    if st.button("Send Drawing Facts to Validation Engine", type="primary"):
        existing_docs = [
            d for d in st.session_state.get("documents", [])
            if d.document_name != drawing_doc.document_name
        ]
        existing_docs.append(drawing_doc)
        st.session_state["documents"] = existing_docs
        observations = validate_documents(existing_docs)
        st.session_state["observations"] = observations

        drawing_related = [
            o for o in observations
            if any(ref.document_name == drawing_doc.document_name for ref in o.evidence)
        ]
        st.success(
            f"Added {drawing_doc.document_name} to active validation session "
            f"({len(observations)} total observations; {len(drawing_related)} involving this drawing)."
        )
        if drawing_related:
            rel_rows = [
                {
                    "Rule": o.rule_id,
                    "Severity": o.severity,
                    "Title": o.title,
                    "Description": o.description,
                }
                for o in drawing_related
            ]
            st.dataframe(pd.DataFrame(rel_rows), width="stretch", hide_index=True)

    st.divider()
    st.subheader("Page-by-Page Summary")
    summary_rows = [
        {
            "Page": p["page_number"],
            "Source Mode": p["source_mode"],
            "Images": p["image_count"],
            "Dimensions": len(p["dimensions"]),
            "Chainages": len(p["chainages"]),
            "Structured Facts": len(p["facts"]),
            "Scales": ", ".join(p["scales"]),
        }
        for p in pages_info
    ]
    st.dataframe(pd.DataFrame(summary_rows), width="stretch", hide_index=True)

    st.divider()
    page_numbers = [p["page_number"] for p in pages_info]
    selected_page = st.selectbox("Select page to preview", page_numbers)
    page_data = pages_info[selected_page - 1]

    left_col, right_col = st.columns([3, 2])
    with left_col:
        with st.spinner("Rendering page preview..."):
            png_bytes = render_pdf_page_png(file_bytes, selected_page, dpi=150)
        st.image(png_bytes, caption=f"{filename} — Page {selected_page}", width="stretch")

    with right_col:
        st.subheader(f"Page {selected_page} Callouts")
        st.write(f"**Source Mode:** {page_data['source_mode']} (confidence: {page_data['confidence']})")
        st.write("**Scales:**", ", ".join(page_data["scales"]) or "None detected")
        st.write("**Chainages:**", ", ".join(page_data["chainages"]) or "None detected")
        st.write("**Dimensions:**", ", ".join(page_data["dimensions"]) or "None detected")
        if page_data["text_preview"]:
            with st.expander("Extracted Text / OCR Preview"):
                st.text(page_data["text_preview"])
        else:
            st.warning("No readable text or OCR output on this page.")
else:
    documents = st.session_state.get("documents", [])
    drawing_docs = [d for d in documents if d.document_type == "DRAWING"]
    if drawing_docs:
        st.info(
            f"{len(drawing_docs)} DRAWING document(s) are loaded in session state. "
            "Upload the drawing PDF above to render high-resolution previews and extract parameters."
        )
