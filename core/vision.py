"""
Drawing inspection and parameter extraction module for DPR Insight AI.

Identifies drawing pages in PDFs, renders page previews via PyMuPDF,
runs selective Tesseract OCR on raster/low-text drawing pages, and maps
detected parameters into schema-compliant DocumentData / ExtractedFact objects.
"""

from __future__ import annotations

import re
import shutil
from io import BytesIO
from pathlib import Path
from typing import Any

import pymupdf
from PIL import Image, ImageOps

try:
    import pytesseract
except ImportError:  # pragma: no cover - optional runtime dependency
    pytesseract = None

from core.numeric_utils import numeric_value
from core.schemas import DocumentData, ExtractedFact, SourceReference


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
    "median",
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

DRAWING_PARAM_PATTERNS = [
    (
        "carriageway_width",
        "GEOMETRY",
        "m",
        re.compile(
            r"(?:carriageway|main\s+carriageway|mcw)\s*(?:width)?\s*[:\-–=]?\s*([0-9]+(?:\.[0-9]+)?)\s*(m|mm)\b",
            re.IGNORECASE,
        ),
        True,
    ),
    (
        "shoulder_width",
        "GEOMETRY",
        "m",
        re.compile(
            r"(?:paved|earthen|granular)?\s*shoulder\s*(?:width)?\s*[:\-–=]?\s*([0-9]+(?:\.[0-9]+)?)\s*(m|mm)\b",
            re.IGNORECASE,
        ),
        True,
    ),
    (
        "design_speed",
        "TECHNICAL",
        "km/h",
        re.compile(
            r"design\s+speed\s*[:\-–=]?\s*([0-9]+(?:\.[0-9]+)?)\s*(kmph|km/h|km/hr)\b",
            re.IGNORECASE,
        ),
        True,
    ),
    (
        "number_of_lanes",
        "GEOMETRY",
        "count",
        re.compile(
            r"(?:([0-9]+)\s*-?\s*lane\s+(?:carriageway|highway|road)|lanes\s*[:\-–=]\s*([0-9]+))\b",
            re.IGNORECASE,
        ),
        True,
    ),
]


def _ocr_available() -> bool:
    return pytesseract is not None and shutil.which("tesseract") is not None


def _ocr_page(page: pymupdf.Page, dpi: int = 180) -> str:
    if not _ocr_available():
        return ""
    pix = page.get_pixmap(dpi=dpi)
    with Image.open(BytesIO(pix.tobytes("png"))) as img:
        gray = ImageOps.autocontrast(img.convert("L"))
        return pytesseract.image_to_string(gray).strip()


def _normalize_unit(raw_unit: str | None, default_unit: str | None) -> str | None:
    if not raw_unit:
        return default_unit
    u = raw_unit.strip().lower()
    if u in {"kmph", "km/h", "km/hr"}:
        return "km/h"
    if u in {"m", "mm", "km"}:
        return u
    return default_unit


def inspect_drawing_pdf(
    file_bytes: bytes,
    filename: str,
    enable_ocr: bool = True,
    max_ocr_pages: int = 10,
) -> list[dict[str, Any]]:
    """Inspect drawing pages, run selective OCR, and extract structured parameters."""
    pages_info: list[dict[str, Any]] = []
    ocr_count = 0
    can_ocr = enable_ocr and _ocr_available()

    with pymupdf.open(stream=file_bytes, filetype="pdf") as pdf:
        for page_index, page in enumerate(pdf):
            page_number = page_index + 1
            text = page.get_text("text").strip()
            images = page.get_images(full=False)
            source_mode = "DIGITAL_TEXT"

            if len(text) < 30 and can_ocr and ocr_count < max_ocr_pages:
                ocr_text = _ocr_page(page)
                ocr_count += 1
                if ocr_text:
                    text = ocr_text
                    source_mode = "OCR"

            lowered = text.lower()
            matched_keywords = [kw for kw in DRAWING_KEYWORDS if kw in lowered]
            is_drawing_page = bool(images) or bool(matched_keywords) or len(text) < 50

            dimensions = sorted(set(DIMENSION_PATTERN.findall(text)))[:25]
            chainages = sorted(set(CHAINAGE_PATTERN.findall(text)))[:15]
            scales = sorted(set(SCALE_PATTERN.findall(text)))[:5]

            confidence = 0.8 if source_mode == "DIGITAL_TEXT" and text else (0.5 if source_mode == "OCR" else 0.0)
            facts: list[ExtractedFact] = []
            seen_fields: set[tuple[str, str]] = set()

            for field_name, category, default_unit, pattern, is_num in DRAWING_PARAM_PATTERNS:
                match = pattern.search(text)
                if not match:
                    continue

                raw_val = next((g for g in match.groups() if g is not None), None)
                if raw_val is None:
                    continue

                unit = default_unit
                if match.lastindex and match.lastindex >= 2 and match.group(2) and field_name != "number_of_lanes":
                    unit = _normalize_unit(match.group(2), default_unit)

                val: Any = raw_val
                if is_num:
                    parsed = numeric_value(raw_val)
                    if parsed is None:
                        continue
                    val = float(parsed)

                key = (field_name, str(val))
                if key in seen_fields:
                    continue
                seen_fields.add(key)

                facts.append(
                    ExtractedFact(
                        field_name=field_name,
                        value=val,
                        category=category,
                        unit=unit,
                        source=SourceReference(
                            document_name=filename,
                            page_number=page_number,
                            excerpt=match.group(0).strip()[:180],
                        ),
                        confidence=confidence,
                        metadata={"source_mode": source_mode},
                    )
                )

            if len(chainages) >= 2:
                for fname, ch_val in (("start_chainage", chainages[0]), ("end_chainage", chainages[-1])):
                    facts.append(
                        ExtractedFact(
                            field_name=fname,
                            value=ch_val,
                            category="GEOMETRY",
                            source=SourceReference(
                                document_name=filename,
                                page_number=page_number,
                                excerpt=f"Drawing chainages: {', '.join(chainages[:4])}"[:180],
                            ),
                            confidence=confidence,
                            metadata={"source_mode": source_mode, "section_id": "PROJECT"},
                        )
                    )

            pages_info.append({
                "page_number": page_number,
                "is_drawing_page": is_drawing_page,
                "source_mode": source_mode if text else "NONE",
                "confidence": confidence,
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


def build_drawing_document(
    file_bytes: bytes,
    filename: str,
    enable_ocr: bool = True,
    max_ocr_pages: int = 10,
) -> tuple[DocumentData, list[dict[str, Any]]]:
    """Build a schema-compliant DocumentData(document_type='DRAWING') for validation."""
    pages_info = inspect_drawing_pdf(
        file_bytes,
        filename,
        enable_ocr=enable_ocr,
        max_ocr_pages=max_ocr_pages,
    )

    doc = DocumentData(document_name=filename, document_type="DRAWING")
    stem = Path(filename).stem.strip().replace(" ", "_")[:24] or "DRAWING"

    for p in pages_info:
        page_num = p["page_number"]
        doc.facts.extend(p["facts"])
        if p["text_preview"]:
            doc.text_chunks.append({
                "chunk_id": f"{stem}-P{page_num:03d}",
                "document_name": filename,
                "page_number": page_num,
                "text": p["text_preview"],
                "content": p["text_preview"],
                "source_type": "PDF_TEXT",
                "ocr_used": p["source_mode"] == "OCR",
            })
        if p["source_mode"] == "OCR":
            doc.extraction_warnings.append(
                f"Page {page_num} labels extracted via OCR (confidence {p['confidence']}); do not treat as verified engineering geometry."
            )

    return doc, pages_info


def render_pdf_page_png(file_bytes: bytes, page_number: int, dpi: int = 150) -> bytes:
    """Render a 1-based PDF page to PNG bytes for Streamlit preview."""
    with pymupdf.open(stream=file_bytes, filetype="pdf") as pdf:
        page = pdf[page_number - 1]
        pix = page.get_pixmap(dpi=dpi)
        return pix.tobytes("png")
