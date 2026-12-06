import re

import streamlit as st

import core.rag as rag_module


STOPWORDS = {
    "what", "is", "the", "a", "an", "of", "for", "in", "on", "to", "and",
    "or", "are", "how", "many", "much", "where", "which", "who", "this", "that",
}


def _keyword_fallback(documents, query: str, top_k: int = 5) -> list[dict]:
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
                    "score": float(score),
                    "retrieval_method": "keyword_fallback",
                    "document_name": doc.document_name,
                    "document_type": doc.document_type,
                    "page_number": chunk.get("page_number"),
                    "sheet_name": chunk.get("sheet_name"),
                    "row_number": chunk.get("row_number"),
                    "table_reference": chunk.get("table_reference"),
                    "chunk_id": chunk.get("chunk_id", ""),
                    "text": text,
                })

    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:top_k]


def _render_matches(matches: list[dict], is_semantic: bool) -> None:
    st.subheader(f"Top {len(matches)} Cited Passages")
    for idx, m in enumerate(matches, start=1):
        loc_parts = [m["document_name"]]
        if m.get("page_number") is not None:
            loc_parts.append(f"Page {m['page_number']}")
        if m.get("table_reference"):
            loc_parts.append(m["table_reference"])
        if m.get("sheet_name"):
            loc_parts.append(f"Sheet: {m['sheet_name']}")
        if m.get("row_number") is not None:
            loc_parts.append(f"Row {m['row_number']}")

        score_label = f"similarity: {m['score']:.3f}" if is_semantic else f"keyword hits: {int(m['score'])}"

        with st.container(border=True):
            st.markdown(
                f"**[{idx}] {' | '.join(loc_parts)}** · `{score_label}` · `{m.get('chunk_id', '')}`"
            )
            st.write(m["text"][:1500])


st.title("AI Document Assistant")

index_documents_fn = getattr(rag_module, "index_documents", None)
semantic_search_fn = getattr(rag_module, "semantic_search", None)
rag_ready = callable(index_documents_fn) and callable(semantic_search_fn)

if rag_ready:
    st.info(
        "**Local Semantic Retrieval Mode (`FAISS` + `all-MiniLM-L6-v2`):** "
        "Retrieves cited passages directly from your uploaded documents. "
        "No external LLM is used, and queries without supporting evidence abstain."
    )
else:
    st.info(
        "**Retrieval-Only Mode:** `core/rag.py` semantic index is not yet merged on this branch. "
        "Queries use cited keyword retrieval across uploaded documents."
    )

documents = st.session_state.get("documents", [])

if not documents:
    st.warning("No extracted documents found. Please upload and process documents on the **Upload** page first.")
    st.stop()

doc_signature = tuple((d.document_id, len(d.text_chunks)) for d in documents)

c1, c2, c3 = st.columns([2, 1, 1])
with c1:
    query = st.text_input(
        "Ask a question or search for evidence across uploaded documents",
        placeholder="e.g., carriageway width, design speed, Sagbara, retaining wall...",
    ).strip()
with c2:
    top_k = st.slider("Max Passages", min_value=1, max_value=10, value=5)
with c3:
    min_score = st.slider("Min Similarity", min_value=0.0, max_value=0.8, value=0.25, step=0.05)

if query:
    if rag_ready:
        try:
            if st.session_state.get("rag_doc_signature") != doc_signature:
                with st.spinner("Building local FAISS vector index..."):
                    vector_store = index_documents_fn(documents)
                    st.session_state["rag_vector_store"] = vector_store
                    st.session_state["rag_doc_signature"] = doc_signature
            else:
                vector_store = st.session_state["rag_vector_store"]

            st.caption(f"Indexed **{vector_store.size}** passage chunks across **{len(documents)}** document(s).")

            with st.spinner("Searching semantic index..."):
                matches = semantic_search_fn(
                    query=query,
                    vector_store=vector_store,
                    top_k=top_k,
                    min_score=min_score,
                )

            if not matches:
                st.warning(
                    "Insufficient evidence: No passages in the uploaded documents met the "
                    f"minimum semantic similarity threshold ({min_score:.2f})."
                )
            else:
                _render_matches(matches, is_semantic=True)
            st.stop()
        except Exception as exc:
            st.warning(f"Semantic search unavailable ({exc}); falling back to keyword retrieval.")

    fallback_matches = _keyword_fallback(documents, query, top_k=top_k)
    if not fallback_matches:
        st.warning("Insufficient evidence: No matching passages found.")
    else:
        _render_matches(fallback_matches, is_semantic=False)
