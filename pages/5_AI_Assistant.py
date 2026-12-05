import re

import streamlit as st

import core.rag as rag_module


STOPWORDS = {
    "what", "is", "the", "a", "an", "of", "for", "in", "on", "to", "and",
    "or", "are", "how", "many", "much", "where", "which", "who", "this", "that",
}


def _retrieve_matching_chunks(documents, query: str, top_k: int = 5) -> list[dict]:
    tokens = [
        t for t in re.findall(r"[a-z0-9]+", query.lower())
        if len(t) > 2 and t not in STOPWORDS
    ]
    if not tokens:
        tokens = [t for t in query.lower().split() if t]

    scored = []
    for doc in documents:
        for chunk in doc.text_chunks:
            text = chunk.get("text") or ""
            if not isinstance(text, str) or not text.strip():
                continue
            lowered = text.lower()
            score = sum(lowered.count(tok) for tok in tokens)
            if score > 0:
                scored.append({
                    "score": score,
                    "document_name": doc.document_name,
                    "document_type": doc.document_type,
                    "page_number": chunk.get("page_number"),
                    "sheet_name": chunk.get("sheet_name"),
                    "table_reference": chunk.get("table_reference"),
                    "chunk_id": chunk.get("chunk_id", ""),
                    "text": text,
                })

    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:top_k]


st.title("AI Assistant")

rag_fn = getattr(rag_module, "answer_query", None) or getattr(rag_module, "query_documents", None)

if callable(rag_fn):
    st.caption("Connected to `core/rag.py` RAG backend.")
else:
    st.info(
        "**Retrieval-Only Mode:** Generative RAG (`core/rag.py`) is not yet integrated. "
        "Queries currently return matching source excerpts and citations directly from your uploaded documents."
    )

documents = st.session_state.get("documents", [])

if not documents:
    st.warning("No extracted documents found. Please upload and process documents on the **Upload** page first.")
    st.stop()

query = st.text_input(
    "Ask a question or search for evidence across uploaded documents",
    placeholder="e.g., carriageway width, design speed, Sagbara, retaining wall...",
).strip()

if query:
    if callable(rag_fn):
        with st.spinner("Querying RAG backend..."):
            result = rag_fn(query, documents)
        st.write(result)
    else:
        matches = _retrieve_matching_chunks(documents, query, top_k=5)
        if not matches:
            st.warning(
                "Insufficient evidence: No matching passages were found in the currently uploaded documents for this query."
            )
        else:
            st.subheader(f"Top {len(matches)} Source Matches")
            for idx, m in enumerate(matches, start=1):
                loc_parts = [m["document_name"]]
                if m["page_number"] is not None:
                    loc_parts.append(f"Page {m['page_number']}")
                if m["table_reference"]:
                    loc_parts.append(m["table_reference"])
                if m["sheet_name"]:
                    loc_parts.append(f"Sheet: {m['sheet_name']}")

                with st.container(border=True):
                    st.markdown(f"**[{idx}] {' | '.join(loc_parts)}** (`{m['chunk_id']}`)")
                    st.text(m["text"][:1200])
