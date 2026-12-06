
"""
RAG backend for DPR Insight AI.

Stage 1:
- Document chunking
- Source metadata preservation
- PDF and Excel content preparation

Future stages:
- Embedding generation
- FAISS vector indexing
- Hybrid retrieval
- Evidence-based question answering
"""
from __future__ import annotations

import re
import math
from collections import Counter

from dataclasses import dataclass, asdict
from typing import Optional

from core.schemas import DocumentData

from functools import lru_cache

import numpy as np


DEFAULT_CHUNK_SIZE = 200
DEFAULT_CHUNK_OVERLAP = 40


@dataclass
class RAGChunk:
    """A searchable passage with traceable source metadata."""

    chunk_id: str
    document_id: str
    document_name: str
    document_type: str
    text: str

    source_type: str = "UNKNOWN"
    page_number: Optional[int] = None
    sheet_name: Optional[str] = None
    row_number: Optional[int] = None
    table_reference: Optional[str] = None
    parent_chunk_id: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)


def split_text(
    text: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[str]:
    """Split text into overlapping word-based chunks."""

    if chunk_size <= 0:
        raise ValueError("Chunk size must be greater than zero.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(
            "Overlap must be non-negative and smaller than chunk size."
        )

    if not isinstance(text, str) or not text.strip():
        return []

    words = text.split()
    chunks = []

    start = 0

    while start < len(words):
        end = min(start + chunk_size, len(words))

        chunk = " ".join(words[start:end])

        if chunk:
            chunks.append(chunk)

        if end == len(words):
            break

        start = end - overlap

    return chunks


def _build_source_chunks(
    document: DocumentData,
    source_chunk: dict,
    chunk_size: int,
    overlap: int,
    source_index: int,
) -> list[RAGChunk]:
    """Convert one extracted source into searchable RAG chunks."""

    results = []

    parent_id = (
        source_chunk.get("chunk_id")
        or f"SOURCE-{source_index}"
    )

    source_type = source_chunk.get(
        "source_type", "UNKNOWN"
    )

    def add_text(
        text: str,
        row_number: Optional[int] = None,
    ) -> None:

        passages = split_text(
            text,
            chunk_size=chunk_size,
            overlap=overlap,
        )

        for passage in passages:
            chunk_id = (
                f"{document.document_id}:"
                f"{source_index}:"
                f"{len(results) + 1:04d}"
            )

            results.append(
                RAGChunk(
                    chunk_id=chunk_id,
                    document_id=document.document_id,
                    document_name=document.document_name,
                    document_type=document.document_type,
                    text=passage,
                    source_type=source_type,
                    page_number=source_chunk.get(
                        "page_number"
                    ),
                    sheet_name=source_chunk.get(
                        "sheet_name"
                    ),
                    row_number=row_number,
                    table_reference=source_chunk.get(
                        "table_reference"
                    ),
                    parent_chunk_id=parent_id,
                )
            )

    # Excel: process structured rows instead of
    # relying on the limited text preview.
    if source_type == "EXCEL_SHEET":
        rows = source_chunk.get("content")

        if isinstance(rows, list) and rows:
            processed_rows = False

            for row in rows:
                if not isinstance(row, dict):
                    continue

                values = row.get("values", [])

                if not isinstance(values, (list, tuple)):
                    continue

                if not any(
                    value is not None and str(value).strip()
                    for value in values
                ):
                    continue

                text = " | ".join(
                    "" if value is None else str(value)
                    for value in values
                )

                add_text(
                    text,
                    row_number=row.get("row_number"),
                )

                processed_rows = True

            if processed_rows:
                return results

    # PDF text, PDF tables and other extracted content.
    text = source_chunk.get("text")

    if isinstance(text, str):
        add_text(
            text,
            row_number=source_chunk.get("row_number"),
        )

    return results


def build_chunks(
    documents: list[DocumentData],
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[RAGChunk]:
    """Build searchable chunks from extracted documents."""

    # Validate settings even when no documents are supplied.
    split_text("", chunk_size, overlap)

    results = []

    for document in documents:
        for source_index, source_chunk in enumerate(
            document.text_chunks,
            start=1,
        ):
            if not isinstance(source_chunk, dict):
                continue

            results.extend(
                _build_source_chunks(
                    document=document,
                    source_chunk=source_chunk,
                    chunk_size=chunk_size,
                    overlap=overlap,
                    source_index=source_index,
                )
            )

    return results


# ============================================================
# STAGE 2: EMBEDDING GENERATION
# ============================================================

DEFAULT_EMBEDDING_MODEL = (
    "sentence-transformers/all-MiniLM-L6-v2"
)

DEFAULT_TOP_K = 5
DEFAULT_BATCH_SIZE = 32


@lru_cache(maxsize=2)
def get_embedding_model(
    model_name: str = DEFAULT_EMBEDDING_MODEL,
):
    """Load and cache the local sentence transformer."""

    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(
        model_name,
        device="cpu",
    )


def generate_embeddings(
    texts: list[str],
    model=None,
    batch_size: int = DEFAULT_BATCH_SIZE,
) -> np.ndarray:
    """Convert text passages into normalized embeddings."""

    if batch_size <= 0:
        raise ValueError(
            "Batch size must be greater than zero."
        )

    if not texts:
        return np.empty((0, 0), dtype=np.float32)

    if any(
        not isinstance(text, str) or not text.strip()
        for text in texts
    ):
        raise ValueError(
            "All input texts must be non-empty strings."
        )

    if model is None:
        model = get_embedding_model()

    embeddings = model.encode(
        texts,
        batch_size=batch_size,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False,
    )

    embeddings = np.asarray(
        embeddings,
        dtype=np.float32,
    )

    if (
        embeddings.ndim != 2
        or embeddings.shape[0] != len(texts)
        or embeddings.shape[1] == 0
    ):
        raise ValueError(
            "Unexpected embedding dimensions."
        )

    if not np.isfinite(embeddings).all():
        raise ValueError(
            "Embeddings contain invalid values."
        )

    # Ensure unit-length vectors for cosine similarity.
    norms = np.linalg.norm(
        embeddings,
        axis=1,
        keepdims=True,
    )

    if np.any(norms == 0):
        raise ValueError(
            "Zero-length embedding detected."
        )

    embeddings = embeddings / norms

    return np.ascontiguousarray(
        embeddings,
        dtype=np.float32,
    )


# ============================================================
# STAGE 3: FAISS VECTOR INDEX
# ============================================================

@dataclass
class VectorStore:
    """FAISS index with its corresponding source chunks."""

    chunks: list[RAGChunk]
    index: object = None
    dimension: int = 0

    @property
    def size(self) -> int:
        """Return the number of indexed passages."""

        return len(self.chunks)


def build_vector_store(
    chunks: list[RAGChunk],
    model=None,
    batch_size: int = DEFAULT_BATCH_SIZE,
) -> VectorStore:
    """Generate embeddings and create a FAISS index."""

    if not chunks:
        return VectorStore(chunks=[])

    import faiss

    texts = [
        chunk.text
        for chunk in chunks
    ]

    embeddings = generate_embeddings(
        texts=texts,
        model=model,
        batch_size=batch_size,
    )

    dimension = embeddings.shape[1]

    # Inner product on normalized vectors
    # is equivalent to cosine similarity.
    index = faiss.IndexFlatIP(dimension)

    index.add(embeddings)

    return VectorStore(
        chunks=list(chunks),
        index=index,
        dimension=dimension,
    )


def semantic_search(
    query: str,
    vector_store: VectorStore,
    top_k: int = DEFAULT_TOP_K,
    model=None,
    min_score: float = 0.25,
) -> list[dict]:
    """Retrieve relevant source passages using FAISS."""

    if (
        not isinstance(query, str)
        or not query.strip()
    ):
        return []

    if top_k <= 0:
        return []

    if not -1.0 <= min_score <= 1.0:
        raise ValueError(
            "Minimum score must be between -1 and 1."
        )

    if (
        vector_store.index is None
        or vector_store.size == 0
    ):
        return []

    query_embedding = generate_embeddings(
        texts=[query.strip()],
        model=model,
    )

    if (
        query_embedding.shape[1]
        != vector_store.dimension
    ):
        raise ValueError(
            "Query embedding dimension does not "
            "match the vector index."
        )

    result_count = min(
        top_k,
        vector_store.size,
    )

    scores, indices = vector_store.index.search(
        query_embedding,
        result_count,
    )

    results = []

    for score, index_id in zip(
        scores[0],
        indices[0],
    ):
        index_id = int(index_id)

        if (
            index_id < 0
            or index_id >= vector_store.size
        ):
            continue

        similarity = float(
            np.clip(score, -1.0, 1.0)
        )

        if similarity < min_score:
            continue

        chunk = vector_store.chunks[index_id]

        result = chunk.to_dict()

        result["score"] = round(
            similarity, 6
        )

        result["retrieval_method"] = "semantic"

        results.append(result)

    return results


def index_documents(
    documents: list[DocumentData],
    model=None,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> VectorStore:
    """Complete document-to-vector-index pipeline."""

    chunks = build_chunks(
        documents=documents,
        chunk_size=chunk_size,
        overlap=overlap,
    )

    return build_vector_store(
        chunks=chunks,
        model=model,
    )

# ============================================================
# STAGE 4: KEYWORD RETRIEVAL
# ============================================================

STOPWORDS = {
    "what", "is", "the", "a", "an", "of",
    "for", "in", "on", "to", "and", "or",
    "are", "how", "many", "much", "where",
    "which", "who", "this", "that", "was",
    "were", "does", "do", "please", "tell",
    "me", "about", "has", "have",
}


def tokenize(text: str) -> list[str]:
    """Extract searchable technical words and numbers."""

    if not isinstance(text, str):
        return []

    tokens = re.findall(
        r"[a-z0-9]+(?:[.+/-][a-z0-9]+)*",
        text.lower(),
    )

    return [
        token for token in tokens
        if token not in STOPWORDS
    ]


def keyword_search(
    query: str,
    chunks: list[RAGChunk],
    top_k: int = DEFAULT_TOP_K,
) -> list[dict]:
    """Retrieve passages using weighted keyword matching."""

    if top_k <= 0 or not chunks:
        return []

    query_tokens = set(tokenize(query))

    if not query_tokens:
        return []

    tokenized_chunks = [
        Counter(tokenize(chunk.text))
        for chunk in chunks
    ]

    document_frequency = Counter()

    for tokens in tokenized_chunks:
        document_frequency.update(tokens.keys())

    total_chunks = len(chunks)

    results = []

    for chunk, tokens in zip(
        chunks, tokenized_chunks
    ):
        score = 0.0

        for token in query_tokens:
            frequency = tokens.get(token, 0)

            if frequency == 0:
                continue

            inverse_frequency = math.log(
                (total_chunks + 1)
                / (document_frequency[token] + 1)
            ) + 1

            score += (
                (1 + math.log(frequency))
                * inverse_frequency
            )

        if score <= 0:
            continue

        result = chunk.to_dict()

        result["score"] = round(score, 6)
        result["retrieval_method"] = "keyword"

        results.append(result)

    results.sort(
        key=lambda result: result["score"],
        reverse=True,
    )

    return results[:top_k]

# ============================================================
# STAGE 5: HYBRID RETRIEVAL
# ============================================================

DEFAULT_RRF_CONSTANT = 60


def reciprocal_rank_fusion(
    semantic_results: list[dict],
    keyword_results: list[dict],
    top_k: int = DEFAULT_TOP_K,
    rank_constant: int = DEFAULT_RRF_CONSTANT,
) -> list[dict]:
    """Combine semantic and keyword result rankings."""

    if rank_constant <= 0:
        raise ValueError(
            "Rank constant must be positive."
        )

    if top_k <= 0:
        return []

    combined = {}

    ranked_lists = [
        ("semantic", semantic_results),
        ("keyword", keyword_results),
    ]

    for method, results in ranked_lists:
        seen = set()

        for rank, result in enumerate(
            results, start=1
        ):
            chunk_id = result["chunk_id"]

            if chunk_id in seen:
                continue

            seen.add(chunk_id)

            if chunk_id not in combined:
                combined[chunk_id] = {
                    **result,
                    "fusion_score": 0.0,
                    "semantic_score": None,
                    "keyword_score": None,
                    "retrieval_methods": [],
                }

            entry = combined[chunk_id]

            entry["fusion_score"] += (
                1 / (rank_constant + rank)
            )

            entry[f"{method}_score"] = result.get(
                "score"
            )

            entry["retrieval_methods"].append(
                method
            )

    ranked = sorted(
        combined.values(),
        key=lambda result: result["fusion_score"],
        reverse=True,
    )

    for result in ranked:
        result["score"] = round(
            result["fusion_score"], 8
        )

        result["retrieval_method"] = (
            "hybrid"
            if len(result["retrieval_methods"]) > 1
            else result["retrieval_methods"][0]
        )

    return ranked[:top_k]


def hybrid_search(
    query: str,
    vector_store: VectorStore,
    top_k: int = DEFAULT_TOP_K,
    model=None,
    min_semantic_score: float = 0.25,
) -> list[dict]:
    """Search documents using semantic and keyword retrieval."""

    if not isinstance(query, str) or not query.strip():
        return []

    if top_k <= 0 or vector_store.size == 0:
        return []

    candidate_count = max(top_k * 3, 10)

    semantic_results = semantic_search(
        query=query,
        vector_store=vector_store,
        top_k=candidate_count,
        model=model,
        min_score=min_semantic_score,
    )

    keyword_results = keyword_search(
        query=query,
        chunks=vector_store.chunks,
        top_k=candidate_count,
    )

    return reciprocal_rank_fusion(
        semantic_results=semantic_results,
        keyword_results=keyword_results,
        top_k=top_k,
    )

# ============================================================
# STAGE 6: EVIDENCE-BASED QUERY INTERFACE
# ============================================================

def answer_query(
    query: str,
    documents: list[DocumentData],
    top_k: int = DEFAULT_TOP_K,
    vector_store: VectorStore | None = None,
    model=None,
    search_mode: str = "hybrid",
    min_semantic_score: float = 0.25,
) -> dict:
    """Return evidence-backed search results.

    No unsupported factual answer is generated.
    """
    if not -1.0 <= min_semantic_score <= 1.0:
            raise ValueError(
            "Minimum semantic score must be between -1 and 1."
        )
    if search_mode not in {
        "hybrid", "semantic", "keyword"
    }:
        raise ValueError("Unsupported search mode.")

    response = {
        "query": query,
        "status": "success",
        "message": "",
        "search_mode": search_mode,
        "indexed_chunks": 0,
        "sources": [],
        "warnings": [],
    }

    if (
        not isinstance(query, str)
        or not query.strip()
    ):
        response["status"] = "invalid_query"
        response["message"] = (
            "Please enter a valid question."
        )
        return response

    if not documents:
        response["status"] = "no_documents"
        response["message"] = (
            "Upload and process documents first."
        )
        return response

    chunks = (
        vector_store.chunks
        if vector_store is not None
        else build_chunks(documents)
    )

    response["indexed_chunks"] = len(chunks)

    if not chunks:
        response["status"] = "no_content"
        response["message"] = (
            "No searchable content was extracted."
        )
        return response

    try:
        if search_mode == "keyword":

            sources = keyword_search(
                query=query,
                chunks=chunks,
                top_k=top_k,
            )

        else:
            if vector_store is None:
                vector_store = build_vector_store(
                    chunks=chunks,
                    model=model,
                )

            if search_mode == "semantic":

                sources = semantic_search(
                query=query,
    vector_store=vector_store,
    top_k=top_k,
    model=model,
    min_score=min_semantic_score,
)

            else:

                sources = hybrid_search(
    query=query,
    vector_store=vector_store,
    top_k=top_k,
    model=model,
    min_semantic_score=min_semantic_score,
)

    except Exception as exc:

        response["warnings"].append(
            f"AI retrieval unavailable: "
            f"{type(exc).__name__}: {exc}"
        )

        response["search_mode"] = (
            "keyword_fallback"
        )

        sources = keyword_search(
            query=query,
            chunks=chunks,
            top_k=top_k,
        )

    response["sources"] = sources

    if not sources:
        response["status"] = (
            "insufficient_evidence"
        )

        response["message"] = (
            "Insufficient matching evidence was found "
            "in the uploaded documents."
        )

    else:
        response["message"] = (
            f"Found {len(sources)} relevant source "
            "passage(s). Review the original evidence "
            "before drawing technical conclusions."
        )

    return response