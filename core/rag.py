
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

from dataclasses import dataclass, asdict
from typing import Optional

from core.schemas import DocumentData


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
