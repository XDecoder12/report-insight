"""
Normalization module for DPR Insight AI.

Converts raw extracted PDF and Excel content into structured
ExtractedFact and BOQItem records with SourceReference evidence.
"""

from __future__ import annotations

import re
from typing import Any, Optional

from core.numeric_utils import numeric_value
from core.schemas import BOQItem, DocumentData, ExtractedFact, SourceReference


TOTAL_ROW_PATTERN = re.compile(
    r"^\s*(sub[\s\-]*total|total(\s+of.*)?|grand\s+total|net\s+total|"
    r"abstract\s+total|carry\s+over|c/o|b/f|brought\s+forward)\b",
    re.IGNORECASE,
)

HEADER_ALIASES = {
    "item_code": [
        "item", "item_no", "item_number", "sr_no", "s_no",
        "sl_no", "serial_no", "code", "boq_item",
    ],
    "description": [
        "description", "particulars", "item_description",
        "work_description", "description_of_item", "name_of_work",
    ],
    "unit": ["unit", "uom", "measurement_unit", "units"],
    "quantity": ["quantity", "qty", "est_qty", "estimated_quantity"],
    "rate": ["rate", "unit_rate", "rate_rs", "rate_inr"],
    "amount": ["amount", "total", "total_amount", "amount_rs", "amount_inr"],
}


def normalize_header(value: Any) -> str:
    if value is None:
        return ""
    cleaned = str(value).strip().lower()
    cleaned = re.sub(r"[^a-z0-9]+", "_", cleaned)
    return cleaned.strip("_")


def identify_boq_columns(headers: list[Any]) -> dict[str, int]:
    normalized = [normalize_header(header) for header in headers]
    result: dict[str, int] = {}

    for field, possible_names in HEADER_ALIASES.items():
        for index, header in enumerate(normalized):
            if not header:
                continue
            if header in possible_names or any(
                header.startswith(name + "_") for name in possible_names
            ):
                result[field] = index
                break

    return result


def _to_number(value: Any) -> Optional[float]:
    parsed = numeric_value(value)
    return float(parsed) if parsed is not None else None


def _is_total_or_summary_row(
    item_code: str,
    description: str,
    quantity: Optional[float],
    rate: Optional[float],
) -> bool:
    desc_clean = description.strip()
    code_clean = item_code.strip()

    if TOTAL_ROW_PATTERN.match(desc_clean) or TOTAL_ROW_PATTERN.match(code_clean):
        return True

    lowered = desc_clean.lower()
    if (
        ("total" in lowered or "grand total" in lowered or "sub total" in lowered)
        and quantity is None
        and rate is None
    ):
        return True

    return False


def _make_excerpt(values: list[Any], max_len: int = 180) -> Optional[str]:
    joined = " | ".join(str(v).strip() for v in values if v is not None and str(v).strip())
    if not joined:
        return None
    return joined[:max_len]


def normalize_documents(documents: list[DocumentData]) -> list[DocumentData]:
    for document in documents:
        document.facts = []
        document.boq_items = []
        seen_fact_keys: set[tuple[str, str]] = set()

        for chunk in document.text_chunks:
            source_type = chunk.get("source_type")

            if source_type == "EXCEL_SHEET":
                _normalize_excel_chunk(document, chunk)
            elif source_type == "PDF_TABLE":
                _normalize_pdf_table(document, chunk)
            elif source_type == "PDF_TEXT":
                _extract_facts_from_text_chunk(document, chunk, seen_fact_keys)

    return documents


def _normalize_excel_chunk(document: DocumentData, chunk: dict[str, Any]) -> None:
    rows = chunk.get("content", [])
    if not rows:
        return

    raw_rows = [row.get("values", []) for row in rows]
    header_index = None
    columns: dict[str, int] = {}

    for index, row in enumerate(raw_rows[:40]):
        candidate = identify_boq_columns(row)
        if "description" in candidate and (
            "quantity" in candidate or "amount" in candidate or "rate" in candidate
        ):
            header_index = index
            columns = candidate
            break

    if header_index is None:
        return

    sheet_name = chunk.get("sheet_name")

    for index in range(header_index + 1, len(raw_rows)):
        row = raw_rows[index]
        row_number = rows[index].get("row_number")

        def get_value(field: str) -> Any:
            col_idx = columns.get(field)
            if col_idx is None or col_idx >= len(row):
                return None
            return row[col_idx]

        description = get_value("description")
        if description is None or not str(description).strip():
            continue

        desc_str = str(description).strip()
        code_str = str(get_value("item_code") or "").strip()
        qty = _to_number(get_value("quantity"))
        rate = _to_number(get_value("rate"))
        amount = _to_number(get_value("amount"))
        unit_raw = get_value("unit")
        unit_str = str(unit_raw).strip() if unit_raw is not None and str(unit_raw).strip() else None

        source = SourceReference(
            document_name=document.document_name,
            sheet_name=sheet_name,
            row_number=row_number,
            excerpt=_make_excerpt(row),
        )

        if _is_total_or_summary_row(code_str, desc_str, qty, rate):
            if amount is not None and "grand" in desc_str.lower():
                document.facts.append(
                    ExtractedFact(
                        field_name="boq_total",
                        value=amount,
                        category="FINANCIAL",
                        unit="INR",
                        source=source,
                        metadata={"section_id": sheet_name or "PROJECT", "scope_complete": False},
                    )
                )
            continue

        if qty is None and rate is None and amount is None and unit_str is None:
            continue

        document.boq_items.append(
            BOQItem(
                item_code=code_str,
                description=desc_str,
                unit=unit_str,
                quantity=qty,
                rate=rate,
                amount=amount,
                source=source,
                metadata={"section_id": sheet_name or ""},
            )
        )


def _normalize_pdf_table(document: DocumentData, chunk: dict[str, Any]) -> None:
    table = chunk.get("content", [])
    if len(table) < 2:
        return

    header_index = None
    columns: dict[str, int] = {}

    for idx, candidate_row in enumerate(table[:5]):
        candidate = identify_boq_columns(candidate_row)
        if "description" in candidate and (
            "quantity" in candidate or "amount" in candidate or "rate" in candidate
        ):
            header_index = idx
            columns = candidate
            break

    if header_index is None:
        return

    page_number = chunk.get("page_number")
    table_ref = chunk.get("table_reference")

    for row_offset, row in enumerate(table[header_index + 1:], start=header_index + 1):
        def get_value(field: str) -> Any:
            col_idx = columns.get(field)
            if col_idx is None or col_idx >= len(row):
                return None
            return row[col_idx]

        description = get_value("description")
        if description is None or not str(description).strip():
            continue

        desc_str = str(description).strip()
        code_str = str(get_value("item_code") or "").strip()
        qty = _to_number(get_value("quantity"))
        rate = _to_number(get_value("rate"))
        amount = _to_number(get_value("amount"))
        unit_raw = get_value("unit")
        unit_str = str(unit_raw).strip() if unit_raw is not None and str(unit_raw).strip() else None

        source = SourceReference(
            document_name=document.document_name,
            page_number=page_number,
            table_reference=table_ref,
            row_number=row_offset + 1,
            excerpt=_make_excerpt(row),
        )

        if _is_total_or_summary_row(code_str, desc_str, qty, rate):
            continue

        if qty is None and rate is None and amount is None and unit_str is None:
            continue

        document.boq_items.append(
            BOQItem(
                item_code=code_str,
                description=desc_str,
                unit=unit_str,
                quantity=qty,
                rate=rate,
                amount=amount,
                source=source,
            )
        )


TEXT_FACT_PATTERNS = [
    (
        "project_name",
        "PROJECT",
        None,
        re.compile(
            r"(?:name\s+of\s+(?:the\s+)?(?:project|work)|project\s+name|project\s+title)\s*[:\-–]\s*([^\n]{5,160})",
            re.IGNORECASE,
        ),
        False,
    ),
    (
        "project_length",
        "PROJECT",
        "km",
        re.compile(
            r"(?:total\s+)?(?:project|road|highway|corridor)?\s*length\s*(?:of\s+(?:the\s+)?(?:project|road|highway))?\s*[:\-–=]?\s*([0-9]+(?:\.[0-9]+)?)\s*(km|kms|kilometres|kilometers|m|metres|meters)\b",
            re.IGNORECASE,
        ),
        True,
    ),
    (
        "completion_period",
        "PROJECT",
        "months",
        re.compile(
            r"(?:completion\s+period|construction\s+period|period\s+of\s+completion|duration)\s*[:\-–=]?\s*([0-9]+(?:\.[0-9]+)?)\s*(months?|days?|years?)\b",
            re.IGNORECASE,
        ),
        True,
    ),
    (
        "number_of_lanes",
        "GEOMETRY",
        "count",
        re.compile(
            r"(?:number\s+of\s+lanes|lane\s+configuration|lanes)\s*[:\-–=]?\s*([0-9]+)\s*(?:-?\s*lane)?\b",
            re.IGNORECASE,
        ),
        True,
    ),
    (
        "carriageway_width",
        "GEOMETRY",
        "m",
        re.compile(
            r"carriageway\s+width\s*[:\-–=]?\s*([0-9]+(?:\.[0-9]+)?)\s*(m|metres|meters|mm)\b",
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
        "start_chainage",
        "GEOMETRY",
        None,
        re.compile(
            r"(?:start|starting|from|initial)\s+chainage\s*[:\-–=]?\s*((?:km\s*)?[0-9]+\s*\+\s*[0-9]+(?:\.[0-9]+)?|[0-9]+(?:\.[0-9]+)?\s*km)",
            re.IGNORECASE,
        ),
        False,
    ),
    (
        "end_chainage",
        "GEOMETRY",
        None,
        re.compile(
            r"(?:end|ending|to|terminal)\s+chainage\s*[:\-–=]?\s*((?:km\s*)?[0-9]+\s*\+\s*[0-9]+(?:\.[0-9]+)?|[0-9]+(?:\.[0-9]+)?\s*km)",
            re.IGNORECASE,
        ),
        False,
    ),
]


def _normalize_unit_label(raw_unit: Optional[str], default_unit: Optional[str]) -> Optional[str]:
    if not raw_unit:
        return default_unit
    u = raw_unit.strip().lower()
    if u in {"km", "kms", "kilometre", "kilometres", "kilometer", "kilometers"}:
        return "km"
    if u in {"m", "metre", "metres", "meter", "meters"}:
        return "m"
    if u in {"kmph", "km/h", "km/hr"}:
        return "km/h"
    if u.startswith("month"):
        return "months"
    if u.startswith("day"):
        return "days"
    if u.startswith("year"):
        return "years"
    return raw_unit.strip()


def _extract_facts_from_text_chunk(
    document: DocumentData,
    chunk: dict[str, Any],
    seen_fact_keys: set[tuple[str, str]],
) -> None:
    text = chunk.get("text") or chunk.get("content") or ""
    if not isinstance(text, str) or not text.strip():
        return

    page_number = chunk.get("page_number")

    for field_name, category, default_unit, pattern, is_numeric in TEXT_FACT_PATTERNS:
        match = pattern.search(text)
        if not match:
            continue

        raw_val = match.group(1).strip()
        unit = default_unit
        if match.lastindex and match.lastindex >= 2 and match.group(2):
            unit = _normalize_unit_label(match.group(2), default_unit)

        value: Any = _to_number(raw_val) if is_numeric else raw_val
        if value is None:
            continue

        dedup_key = (field_name, str(value).lower())
        if dedup_key in seen_fact_keys:
            continue
        seen_fact_keys.add(dedup_key)

        excerpt = match.group(0).strip()[:180]
        source = SourceReference(
            document_name=document.document_name,
            page_number=page_number,
            excerpt=excerpt,
        )

        metadata: dict[str, Any] = {}
        if field_name in {"project_length", "start_chainage", "end_chainage"}:
            metadata["section_id"] = "PROJECT"

        document.facts.append(
            ExtractedFact(
                field_name=field_name,
                value=value,
                category=category,
                unit=unit,
                source=source,
                confidence=0.8,
                metadata=metadata,
            )
        )
