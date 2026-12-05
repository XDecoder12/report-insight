import pandas as pd
import streamlit as st

from core.vision import inspect_drawing_pdf, render_pdf_page_png


st.title("Drawing Analysis")

st.markdown(
    "Inspect highway drawing PDFs (e.g., Typical Cross Sections), preview pages, "
    "and review extracted dimension, chainage, and scale callouts."
)
st.caption(
    "Note: Labels are extracted from the PDF text layer when available. "
    "Scanned/raster-only labels require Tesseract OCR and are never treated as verified engineering geometry."
)

uploaded_drawing = st.file_uploader(
    "Upload a drawing PDF to inspect (recommended: < 200 MB, e.g., NH 753B TCS)",
    type=["pdf"],
    accept_multiple_files=False,
)

if uploaded_drawing is not None:
    file_bytes = uploaded_drawing.getvalue()
    filename = uploaded_drawing.name

    cache_key = f"drawing_analysis::{filename}::{len(file_bytes)}"
    if cache_key not in st.session_state:
        with st.spinner(f"Inspecting drawing pages in {filename}..."):
            st.session_state[cache_key] = inspect_drawing_pdf(file_bytes, filename)

    pages_info = st.session_state[cache_key]
    drawing_pages = [p for p in pages_info if p["is_drawing_page"]]

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Pages", len(pages_info))
    c2.metric("Detected Drawing Pages", len(drawing_pages))
    c3.metric(
        "Pages With Dimension Labels",
        sum(1 for p in pages_info if p["dimensions"]),
    )

    summary_rows = [
        {
            "Page": p["page_number"],
            "Drawing Page": "Yes" if p["is_drawing_page"] else "No",
            "Images": p["image_count"],
            "Dimensions Found": len(p["dimensions"]),
            "Chainages Found": len(p["chainages"]),
            "Scales": ", ".join(p["scales"]),
            "Keywords": ", ".join(p["keywords"][:4]),
        }
        for p in pages_info
    ]
    st.dataframe(pd.DataFrame(summary_rows), use_container_width=True, hide_index=True)

    st.divider()
    page_numbers = [p["page_number"] for p in pages_info]
    selected_page = st.selectbox("Select page to preview", page_numbers)
    page_data = pages_info[selected_page - 1]

    left_col, right_col = st.columns([3, 2])
    with left_col:
        with st.spinner("Rendering page preview..."):
            png_bytes = render_pdf_page_png(file_bytes, selected_page, dpi=150)
        st.image(png_bytes, caption=f"{filename} — Page {selected_page}", use_container_width=True)

    with right_col:
        st.subheader(f"Page {selected_page} Callouts")
        st.write("**Scales:**", ", ".join(page_data["scales"]) or "None detected")
        st.write("**Chainages:**", ", ".join(page_data["chainages"]) or "None detected")
        st.write("**Dimensions:**", ", ".join(page_data["dimensions"]) or "None detected")
        if page_data["text_preview"]:
            with st.expander("Raw Text Layer"):
                st.text(page_data["text_preview"])
        else:
            st.warning("No embedded text layer on this page (raster/scanned image).")
else:
    documents = st.session_state.get("documents", [])
    drawing_docs = [d for d in documents if d.document_type == "DRAWING"]
    if drawing_docs:
        st.info(
            f"{len(drawing_docs)} DRAWING document(s) are loaded in Upload session state. "
            "Upload the drawing PDF above to render high-resolution page previews."
        )
