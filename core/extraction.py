"""
Document extraction module for DPR Insight AI.

Supports:
- PDF text extraction using PyMuPDF
- Selective OCR fallback for low-text / scanned PDF pages using Tesseract + Pillow
- PDF table extraction using pdfplumber
- Memory-safe streaming Excel extraction using openpyxl
- Schema-aligned text_chunks with one-based page/row references
"""

from __future__ import annotations

import shutil
from datetime import date, datetime
from io import BytesIO
from pathlib import Path
from typing import Any

import openpyxl
import pdfplumber
import pymupdf
from PIL import Image, ImageOps

try:
    import pytesseract
except ImportError:  # pragma: no cover - optional runtime dependency
    pytesseract = None

from core.schemas import DocumentData


MAX_CONSECUTIVE_EMPTY_ROWS = 200
MAX_ROWS_PER_SHEET = 10000
MAX_OCR_PAGES = 20
LOW_TEXT_THRESHOLD = 30


def is_ocr_available() -> bool:
    return pytesseract is not None and shutil.which("tesseract") is not None


def _ocr_pdf_page(page: pymupdf.Page, dpi: int = 200) -> str:
    """Render a PDF page, apply grayscale + autocontrast, and run Tesseract OCR."""
    if not is_ocr_available():
        return ""
    pix = page.get_pixmap(dpi=dpi)
    with Image.open(BytesIO(pix.tobytes("png"))) as img:
        gray = ImageOps.autocontrast(img.convert("L"))
        return pytesseract.image_to_string(gray).strip()


def _clean_value(value: Any) -> Any:
    """Convert cell/table values into JSON-compatible Python primitives."""
    if value is None:
        return None
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if hasattr(value, "item"):
        value = value.item()
    if isinstance(value, float):
        if value != value:
            return None
        return value
    if isinstance(value, str):
        stripped = value.strip()
        return stripped if stripped else None
    return value


def _trim_row(row: tuple[Any, ...] | list[Any]) -> list[Any]:
    """Clean row values and trim trailing None cells."""
    cleaned = [_clean_value(cell) for cell in row]
    while cleaned and cleaned[-1] is None:
        cleaned.pop()
    return cleaned


def _make_chunk_id(filename: str, suffix: str) -> str:
    stem = Path(filename).stem.strip().replace(" ", "_")[:24] or "DOC"
    return f"{stem}-{suffix}"


def _resolve_input(
    file_or_bytes: Any,
    filename: str | None = None,
) -> tuple[bytes, str]:
    """Accept bytes, Path, str path, or file-like/UploadedFile objects."""
    if isinstance(file_or_bytes, (bytes, bytearray)):
        if not filename:
            raise ValueError("filename is required when passing raw bytes.")
        return bytes(file_or_bytes), filename

    if isinstance(file_or_bytes, (str, Path)):
        path = Path(file_or_bytes).expanduser()
        if not path.exists() or not path.is_file():
            raise ValueError(f"File not found: {path}")
        return path.read_bytes(), filename or path.name

    if hasattr(file_or_bytes, "getvalue"):
        resolved_name = filename or getattr(file_or_bytes, "name", None)
        if not resolved_name:
            raise ValueError("Unable to determine filename from file-like object.")
        return file_or_bytes.getvalue(), resolved_name

    if hasattr(file_or_bytes, "read"):
        resolved_name = filename or getattr(file_or_bytes, "name", None)
        if not resolved_name:
            raise ValueError("Unable to determine filename from stream.")
        data = file_or_bytes.read()
        return data, resolved_name

    raise ValueError("Unsupported input type for extract_document.")


def extract_pdf(
    file_bytes: bytes,
    filename: str,
    document_type: str = "DPR",
    enable_ocr: bool = True,
) -> DocumentData:
    document = DocumentData(
        document_name=filename,
        document_type=document_type,
    )

    if not file_bytes:
        document.extraction_warnings.append("Uploaded PDF file is empty.")
        return document

    try:
        ocr_pages_used = 0
        ocr_available = enable_ocr and is_ocr_available()

        with pymupdf.open(stream=file_bytes, filetype="pdf") as pdf:
            for page_index, page in enumerate(pdf):
                page_number = page_index + 1
                text = page.get_text("text").strip()
                ocr_used = False

                if len(text) < LOW_TEXT_THRESHOLD:
                    if ocr_available and ocr_pages_used < MAX_OCR_PAGES:
                        try:
                            ocr_text = _ocr_pdf_page(page)
                            ocr_pages_used += 1
                            if ocr_text:
                                text = ocr_text
                                ocr_used = True
                                document.extraction_warnings.append(
                                    f"Page {page_number} extracted via OCR (verify against original scan)."
                                )
                            else:
                                document.extraction_warnings.append(
                                    f"Page {page_number} had low digital text and OCR returned no readable text."
                                )
                        except Exception as ocr_exc:
                            document.extraction_warnings.append(
                                f"Page {page_number} OCR failed: {ocr_exc}"
                            )
                    elif enable_ocr and not ocr_available:
                        document.extraction_warnings.append(
                            f"Page {page_number} has very little extractable text. OCR unavailable (Tesseract not found)."
                        )
                    elif ocr_pages_used >= MAX_OCR_PAGES:
                        document.extraction_warnings.append(
                            f"Page {page_number} skipped for OCR (exceeded {MAX_OCR_PAGES}-page OCR cap)."
                        )

                document.text_chunks.append({
                    "chunk_id": _make_chunk_id(filename, f"P{page_number:03d}"),
                    "document_name": filename,
                    "page_number": page_number,
                    "text": text,
                    "content": text,
                    "source_type": "PDF_TEXT",
                    "ocr_used": ocr_used,
                })

        if document_type.upper() != "DRAWING":
            with pdfplumber.open(BytesIO(file_bytes)) as pdf:
                for page_index, page in enumerate(pdf.pages):
                    page_number = page_index + 1
                    tables = page.extract_tables() or []

                    for table_index, table in enumerate(tables):
                        if not table:
                            continue

                        cleaned_table = [
                            [_clean_value(cell) for cell in row]
                            for row in table
                            if any(_clean_value(cell) is not None for cell in row)
                        ]
                        if not cleaned_table:
                            continue

                        table_ref = f"Page {page_number}, Table {table_index + 1}"
                        table_text = "\n".join(
                            " | ".join("" if c is None else str(c) for c in row)
                            for row in cleaned_table
                        )

                        document.text_chunks.append({
                            "chunk_id": _make_chunk_id(
                                filename, f"P{page_number:03d}-T{table_index + 1:02d}"
                            ),
                            "document_name": filename,
                            "page_number": page_number,
                            "table_reference": table_ref,
                            "text": table_text,
                            "content": cleaned_table,
                            "source_type": "PDF_TABLE",
                        })
        else:
            document.extraction_warnings.append(
                "Table extraction skipped for DRAWING document type; use Drawing Analysis for visual inspection."
            )

    except Exception as exc:
        raise ValueError(f"Unable to extract PDF '{filename}': {exc}") from exc

    if not document.text_chunks:
        document.extraction_warnings.append(
            "No extractable text or tables were found."
        )

    return document


def extract_excel(
    file_bytes: bytes,
    filename: str,
    document_type: str = "BOQ",
) -> DocumentData:
    document = DocumentData(
        document_name=filename,
        document_type=document_type,
    )

    if not file_bytes:
        document.extraction_warnings.append("Uploaded Excel file is empty.")
        return document

    wb = None
    try:
        wb = openpyxl.load_workbook(
            BytesIO(file_bytes),
            read_only=True,
            data_only=True,
        )

        if not wb.sheetnames:
            document.extraction_warnings.append(
                "The Excel workbook contains no readable sheets."
            )
            return document

        for sheet_index, sheet_name in enumerate(wb.sheetnames, start=1):
            ws = wb[sheet_name]
            rows: list[dict[str, Any]] = []
            text_lines: list[str] = []
            consecutive_empty = 0
            saw_data = False

            for row_number, raw_row in enumerate(ws.iter_rows(values_only=True), start=1):
                cleaned_row = _trim_row(raw_row)

                if not cleaned_row:
                    consecutive_empty += 1
                    limit = MAX_CONSECUTIVE_EMPTY_ROWS if saw_data else 500
                    if consecutive_empty >= limit:
                        break
                    continue

                saw_data = True
                consecutive_empty = 0
                rows.append({
                    "row_number": row_number,
                    "values": cleaned_row,
                })

                if len(text_lines) < 200:
                    text_lines.append(
                        " | ".join("" if v is None else str(v) for v in cleaned_row)
                    )

                if len(rows) >= MAX_ROWS_PER_SHEET:
                    document.extraction_warnings.append(
                        f"Sheet '{sheet_name}' reached row cap ({MAX_ROWS_PER_SHEET}); remaining rows skipped."
                    )
                    break

            if not rows:
                continue

            document.text_chunks.append({
                "chunk_id": _make_chunk_id(filename, f"S{sheet_index:02d}"),
                "document_name": filename,
                "page_number": None,
                "sheet_name": sheet_name,
                "row_number": rows[0]["row_number"],
                "text": "\n".join(text_lines),
                "content": rows,
                "source_type": "EXCEL_SHEET",
            })

    except Exception as exc:
        raise ValueError(f"Unable to extract Excel file '{filename}': {exc}") from exc
    finally:
        if wb is not None:
            wb.close()

    if not document.text_chunks:
        document.extraction_warnings.append(
            "No non-empty worksheets were found in the Excel file."
        )

    return document


def extract_document(
    file_bytes: Any,
    filename: str | None = None,
    document_type: str = "DPR",
    enable_ocr: bool = True,
) -> DocumentData:
    raw_bytes, resolved_name = _resolve_input(file_bytes, filename)
    extension = Path(resolved_name).suffix.lower()

    if extension == ".pdf":
        return extract_pdf(raw_bytes, resolved_name, document_type, enable_ocr=enable_ocr)
    if extension in {".xlsx", ".xlsm"}:
        return extract_excel(raw_bytes, resolved_name, document_type)

    raise ValueError(f"Unsupported file format: {extension}")
