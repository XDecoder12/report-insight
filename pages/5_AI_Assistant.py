
import hashlib
import json

import streamlit as st
from core.ui import render_sidebar

from core.rag import (
    answer_query,
    build_chunks,
    build_vector_store,
)


render_sidebar()

st.title("AI Assistant")

st.caption(
    "Evidence-based DPR document intelligence "
    "powered by semantic and keyword retrieval."
)


documents = st.session_state.get(
    "documents", []
)

if not documents:
    st.warning(
        "Upload and process documents on the "
        "Upload page before using the AI Assistant."
    )
    st.stop()


def document_fingerprint(documents):
    """Detect changes to uploaded document content."""

    content = [
        {
            "document_id": doc.document_id,
            "document_name": doc.document_name,
            "document_type": doc.document_type,
            "text_chunks": doc.text_chunks,
        }
        for doc in documents
    ]

    payload = json.dumps(
        content,
        sort_keys=True,
        ensure_ascii=False,
        default=str,
    )

    return hashlib.sha256(
        payload.encode("utf-8")
    ).hexdigest()


fingerprint = document_fingerprint(
    documents
)

# Invalidate previous results and vectors when
# uploaded document content changes.
if (
    st.session_state.get("rag_fingerprint")
    != fingerprint
):
    st.session_state["rag_fingerprint"] = (
        fingerprint
    )

    st.session_state["rag_chunks"] = (
        build_chunks(documents)
    )

    st.session_state.pop(
        "rag_vector_store", None
    )

    st.session_state.pop(
        "rag_result", None
    )


chunks = st.session_state.get(
    "rag_chunks", []
)

vector_store = st.session_state.get(
    "rag_vector_store"
)


col1, col2, col3 = st.columns(3)

col1.metric(
    "Uploaded Documents",
    len(documents),
)

col2.metric(
    "Searchable Chunks",
    len(chunks),
)

col3.metric(
    "Vector Index",
    "Ready" if vector_store is not None
    else "Not built",
)


st.divider()


if not chunks:
    st.warning(
        "No searchable text was extracted "
        "from these documents."
    )
    st.stop()


search_mode = st.selectbox(
    "Search mode",
    options=[
        "hybrid",
        "semantic",
        "keyword",
    ],
    format_func=lambda value: {
        "hybrid": "Hybrid Search (Recommended)",
        "semantic": "Semantic Search",
        "keyword": "Keyword Search",
    }[value],
)


top_k = st.slider(
    "Number of source results",
    min_value=1,
    max_value=10,
    value=5,
)

min_score = st.slider(
    "Minimum semantic similarity",
    min_value=0.0,
    max_value=0.8,
    value=0.25,
    step=0.05,
    disabled=(search_mode == "keyword"),
    help=(
        "Higher values require stronger semantic "
        "similarity. This is not a factual "
        "confidence score."
    ),
)

if st.button("Build / Rebuild Vector Index"):

    try:

        with st.spinner(
            "Generating document embeddings..."
        ):
            vector_store = build_vector_store(
                chunks
            )

            st.session_state[
                "rag_vector_store"
            ] = vector_store

        st.rerun()

    except Exception as exc:

        st.error(
            f"Unable to build vector index: {exc}"
        )

        st.info(
            "Keyword search remains available."
        )


st.divider()


with st.form("rag_query_form"):

    query = st.text_input(
        "Ask a question about your DPR documents",
        placeholder=(
            "What is the proposed carriageway width?"
        ),
    )

    submitted = st.form_submit_button(
        "Search Documents",
        type="primary",
    )


if submitted:

    if not query.strip():

        st.session_state.pop("rag_result", None)

        st.warning(
            "Please enter a question."
        )

    else:

        with st.spinner(
            "Searching document evidence..."
        ):

            if (
                search_mode != "keyword"
                and vector_store is None
            ):

                try:
                    vector_store = (
                        build_vector_store(chunks)
                    )

                    st.session_state[
                        "rag_vector_store"
                    ] = vector_store

                except Exception as exc:
                    result = answer_query(
                        query=query,
                        documents=documents,
                        top_k=top_k,
                        search_mode="keyword",
                        min_semantic_score=min_score,
                    )

                    result["search_mode"] = (
                        "keyword_fallback"
                    )

                    result["warnings"].append(
                        f"Vector indexing failed: {exc}"
                    )

                else:
                    result = answer_query(
                        query=query,
                        documents=documents,
                        top_k=top_k,
                        vector_store=vector_store,
                        search_mode=search_mode,
                        min_semantic_score=min_score,
                    )

            else:

                result = answer_query(
                    query=query,
                    documents=documents,
                    top_k=top_k,
                    vector_store=vector_store,
                    search_mode=search_mode,
                    min_semantic_score=min_score,
                )

            st.session_state["rag_result"] = (
                result
            )

        st.rerun()


result = st.session_state.get(
    "rag_result"
)


if result:

    st.subheader("Search Results")

    st.text(
        f"Question: {result['query']}"
    )

    st.caption(
        f"Search method: {result['search_mode']}"
    )

    st.info(
        "Local AI Retrieval: FAISS + all-MiniLM-L6-v2. "
        "Search results are retrieved directly from "
        "your uploaded documents. No external LLM "
        "is used to generate answers."
    )
    for warning in result.get(
        "warnings", []
    ):
        st.warning(warning)

    if result["status"] != "success":

        st.warning(result["message"])

    else:

        st.success(result["message"])

        for rank, source in enumerate(
            result["sources"],
            start=1,
        ):

            with st.container(border=True):

                st.text(
                    f"[{rank}] "
                    f"{source['document_name']}"
                )

                location = []

                if source.get("page_number") is not None:
                    location.append(
                        f"Page: {source['page_number']}"
                    )

                if source.get("sheet_name"):
                    location.append(
                        f"Sheet: {source['sheet_name']}"
                    )

                if source.get("row_number") is not None:
                    location.append(
                        f"Row: {source['row_number']}"
                    )

                if source.get("table_reference"):
                    location.append(
                        source["table_reference"]
                    )

                if location:
                    st.caption(
                        " | ".join(location)
                    )

                st.caption(
                    "Retrieval: "
                    f"{source['retrieval_method']}"
                    f" | Ranking score: "
                    f"{source['score']:.4f}"
                )

                st.text(source["text"])

                st.caption(
                    f"Chunk ID: {source['chunk_id']}"
                )


st.divider()

st.caption(
    "DPR Insight AI assists technical review. "
    "Retrieved evidence must be independently "
    "verified by qualified engineers."
)
