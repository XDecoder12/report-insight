"""
Document extraction module for DPR Insight AI.

Supports:
- PDF text extraction using PyMuPDF
- PDF table extraction using pdfplumber
- Excel extraction using pandas
- Multiple-page and multiple-sheet source tracking
"""

from io import BytesIO
from pathlib import Path

import pymupdf
import pdfplumber
import pandas as pd

from core.schemas import DocumentData


def _clean_value(value):
    """Convert pandas/numpy values into serializable Python values."""

    if pd.isna(value):
        return None

    if hasattr(value, "item"):
        return value.item()

    return value


def extract_pdf(
    file_bytes: bytes,
    filename: str,
    document_type: str = "DPR"
) -> DocumentData:

    document = DocumentData(
        document_name=filename,
        document_type=document_type
    )

    try:
        # Extract page-wise text using PyMuPDF.
        with pymupdf.open(
            stream=file_bytes,
            filetype="pdf"
        ) as pdf:

            for page_index, page in enumerate(pdf):

                page_number = page_index + 1
                text = page.get_text("text").strip()

                document.text_chunks.append({
                    "content": text,
                    "page_number": page_number,
                    "source_type": "PDF_TEXT"
                })

                if len(text) < 30:
                    document.extraction_warnings.append(
                        f"Page {page_number} has very little "
                        "extractable text. OCR may be required."
                    )

        # Extract tables using pdfplumber.
        with pdfplumber.open(BytesIO(file_bytes)) as pdf:

            for page_index, page in enumerate(pdf.pages):

                tables = page.extract_tables()

                for table_index, table in enumerate(tables):

                    if not table:
                        continue

                    cleaned_table = [
                        [_clean_value(cell) for cell in row]
                        for row in table
                    ]

                    document.text_chunks.append({
                        "content": cleaned_table,
                        "page_number": page_index + 1,
                        "table_reference": (
                            f"Page {page_index + 1}, "
                            f"Table {table_index + 1}"
                        ),
                        "source_type": "PDF_TABLE"
                    })

    except Exception as exc:

        raise ValueError(
            f"Unable to extract PDF '{filename}': {exc}"
        ) from exc

    if not document.text_chunks:
        document.extraction_warnings.append(
            "No extractable text or tables were found."
        )

    return document


def extract_excel(
    file_bytes: bytes,
    filename: str,
    document_type: str = "BOQ"
) -> DocumentData:

    document = DocumentData(
        document_name=filename,
        document_type=document_type
    )

    try:

        workbook = pd.read_excel(
            BytesIO(file_bytes),
            sheet_name=None,
            header=None,
            dtype=object
        )

        if not workbook:
            document.extraction_warnings.append(
                "The Excel workbook contains no readable sheets."
            )

        for sheet_name, dataframe in workbook.items():

            rows = []

            for row_index, row in dataframe.iterrows():

                cleaned_row = [
                    _clean_value(value)
                    for value in row.tolist()
                ]

                rows.append({
                    "row_number": int(row_index) + 1,
                    "values": cleaned_row
                })

            document.text_chunks.append({
                "sheet_name": sheet_name,
                "content": rows,
                "source_type": "EXCEL_SHEET"
            })

    except Exception as exc:

        raise ValueError(
            f"Unable to extract Excel file '{filename}': {exc}"
        ) from exc

    return document


def extract_document(
    file_bytes: bytes,
    filename: str,
    document_type: str = "DPR"
) -> DocumentData:

    extension = Path(filename).suffix.lower()

    if extension == ".pdf":

        return extract_pdf(
            file_bytes,
            filename,
            document_type
        )

    elif extension in [".xlsx", ".xlsm"]:

        return extract_excel(
            file_bytes,
            filename,
            document_type
        )

    else:

        raise ValueError(
            f"Unsupported file format: {extension}"
        )