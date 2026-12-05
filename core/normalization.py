"""
Normalization module for DPR Insight AI.

Converts raw extracted PDF and Excel content
into structured facts and BOQ items.
"""

import re

from core.schemas import (
    ExtractedFact,
    BOQItem,
    SourceReference
)


def normalize_header(value):

    if value is None:
        return ""

    value = str(value).strip().lower()

    value = re.sub(r"[^a-z0-9]+", "_", value)

    return value.strip("_")


def identify_boq_columns(headers):

    aliases = {
        "item_code": [
            "item", "item_no", "item_number",
            "sr_no", "serial_no", "code"
        ],
        "description": [
            "description", "particulars",
            "item_description", "work_description"
        ],
        "unit": [
            "unit", "uom", "measurement_unit"
        ],
        "quantity": [
            "quantity", "qty"
        ],
        "rate": [
            "rate", "unit_rate"
        ],
        "amount": [
            "amount", "total", "total_amount"
        ]
    }

    normalized = [
        normalize_header(header)
        for header in headers
    ]

    result = {}

    for field, possible_names in aliases.items():

        for index, header in enumerate(normalized):

            if header in possible_names:
                result[field] = index
                break

    return result


def normalize_documents(documents):

    for document in documents:

        document.facts = []
        document.boq_items = []

        for chunk in document.text_chunks:

            source_type = chunk.get("source_type")

            if source_type == "EXCEL_SHEET":

                _normalize_excel_chunk(document, chunk)

            elif source_type == "PDF_TABLE":

                _normalize_pdf_table(document, chunk)

    return documents


def _normalize_excel_chunk(document, chunk):

    rows = chunk.get("content", [])

    if not rows:
        return

    raw_rows = [
        row.get("values", [])
        for row in rows
    ]

    header_index = None
    columns = {}

    for index, row in enumerate(raw_rows):

        candidate = identify_boq_columns(row)

        if "description" in candidate and (
            "quantity" in candidate
            or "amount" in candidate
        ):

            header_index = index
            columns = candidate
            break

    if header_index is None:
        return

    headers = raw_rows[header_index]

    for index in range(header_index + 1, len(raw_rows)):

        row = raw_rows[index]

        def get_value(field):

            column_index = columns.get(field)

            if column_index is None or column_index >= len(row):
                return None

            return row[column_index]

        description = get_value("description")

        if description is None or not str(description).strip():
            continue

        source = SourceReference(
            document_name=document.document_name,
            sheet_name=chunk.get("sheet_name"),
            row_number=rows[index].get("row_number")
        )

        item = BOQItem(
            item_code=str(get_value("item_code") or ""),
            description=str(description).strip(),
            unit=get_value("unit"),
            quantity=_to_number(get_value("quantity")),
            rate=_to_number(get_value("rate")),
            amount=_to_number(get_value("amount")),
            source=source
        )

        document.boq_items.append(item)


def _normalize_pdf_table(document, chunk):

    table = chunk.get("content", [])

    if len(table) < 2:
        return

    columns = identify_boq_columns(table[0])

    if "description" not in columns:
        return

    for row_index, row in enumerate(table[1:], start=1):

        def get_value(field):

            index = columns.get(field)

            if index is None or index >= len(row):
                return None

            return row[index]

        description = get_value("description")

        if not description:
            continue

        source = SourceReference(
            document_name=document.document_name,
            page_number=chunk.get("page_number"),
            table_reference=chunk.get("table_reference"),
            row_number=row_index + 1
        )

        item = BOQItem(
            item_code=str(get_value("item_code") or ""),
            description=str(description).strip(),
            unit=get_value("unit"),
            quantity=_to_number(get_value("quantity")),
            rate=_to_number(get_value("rate")),
            amount=_to_number(get_value("amount")),
            source=source
        )

        document.boq_items.append(item)


def _to_number(value):

    if value is None:
        return None

    try:

        cleaned = str(value).replace(",", "").strip()

        if not cleaned:
            return None

        return float(cleaned)

    except (ValueError, TypeError):
        return None