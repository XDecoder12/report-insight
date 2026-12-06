"""
Drawing inspection module for DPR Insight AI.

Identifies drawing pages in PDFs, renders page previews via PyMuPDF,
and extracts visible label/dimension callouts with SourceReference evidence.
"""

from __future__ import annotations

import re
from typing import Any

import pymupdf

from core.schemas import ExtractedFact, SourceReference


DRAWING_KEYWORDS = (
    "typical cross section",
    "tcs",
    "plan and profile",
    "plan & profile",
    "cross section",
    "road furniture",
    "drawing",
    "scale",
    "carriageway",
    "shoulder",
)

DIMENSION_PATTERN = re.compile(
    r"\b([0-9]+(?:\.[0-9]+)?\s*(?:m|mm|cm|km))\b",
    re.IGNORECASE,
)

CHAINAGE_PATTERN = re.compile(
    r"\b((?:km\s*)?[0-9]+\s*\+\s*[0-9]+(?:\.[0-9]+)?)\b",
    re.IGNORECASE,
)

SCALE_PATTERN = re.compile(
    r"\b(?:scale\s*[:\-]?\s*)?(1\s*:\s*[0-9]+)\b",
    re.IGNORECASE,
)


def inspect_drawing_pdf(file_bytes: bytes, filename: str) -> list[dict[str, Any]]:
    """Return per-page drawing metadata, extracted callouts, and rendered PNG bytes."""
    pages_info: list[dict[str, Any]] = []

    with pymupdf.open(stream=file_bytes, filetype="pdf") as pdf:
        for page_index, page in enumerate(pdf):
            page_number = page_index + 1
            text = page.get_text("text").strip()
            images = page.get_images(full=False)
            lowered = text.lower()

            matched_keywords = [kw for kw in DRAWING_KEYWORDS if kw in lowered]
            is_drawing_page = bool(images) or bool(matched_keywords) or len(text) < 50

            dimensions = sorted(set(DIMENSION_PATTERN.findall(text)))[:25]
            chainages = sorted(set(CHAINAGE_PATTERN.findall(text)))[:15]
            scales = sorted(set(SCALE_PATTERN.findall(text)))[:5]

            facts: list[ExtractedFact] = []
            if dimensions or chainages:
                excerpt = " | ".join(
                    [line.strip() for line in text.splitlines() if line.strip()][:3]
                )[:180]
                facts.append(
                    ExtractedFact(
                        field_name="drawing_labels",
                        value={
                            "dimensions": dimensions,
                            "chainages": chainages,
                            "scales": scales,
                        },
                        category="DRAWING",
                        source=SourceReference(
                            document_name=filename,
                            page_number=page_number,
                            excerpt=excerpt or "Visual drawing page",
                        ),
                        confidence=0.7 if text else 0.0,
                    )
                )

            pages_info.append({
                "page_number": page_number,
                "is_drawing_page": is_drawing_page,
                "image_count": len(images),
                "text_length": len(text),
                "keywords": matched_keywords,
                "dimensions": dimensions,
                "chainages": chainages,
                "scales": scales,
                "facts": facts,
                "text_preview": text[:1500],
            })

    return pages_info


def render_pdf_page_png(file_bytes: bytes, page_number: int, dpi: int = 150) -> bytes:
    """Render a 1-based PDF page to PNG bytes for Streamlit preview."""
    with pymupdf.open(stream=file_bytes, filetype="pdf") as pdf:
        page = pdf[page_number - 1]
        pix = page.get_pixmap(dpi=dpi)
        return pix.tobytes("png")
