
"""
Common data structures for DPR Insight AI.

Shared contract between extraction, validation,
RAG, reporting and Streamlit modules.
"""

from dataclasses import dataclass, field, asdict
from typing import Any, Optional
from uuid import uuid4


SCHEMA_VERSION = "1.0"


def generate_id() -> str:
    return str(uuid4())


@dataclass
class SourceReference:
    document_name: str

    page_number: Optional[int] = None
    table_reference: Optional[str] = None
    sheet_name: Optional[str] = None
    row_number: Optional[int] = None
    excerpt: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class ExtractedFact:
    field_name: str
    value: Any
    category: str
    source: SourceReference

    unit: Optional[str] = None
    fact_id: str = field(default_factory=generate_id)
    confidence: Optional[float] = None
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class BOQItem:
    item_code: str
    description: str
    unit: Optional[str]
    quantity: Optional[float]
    rate: Optional[float]
    amount: Optional[float]
    source: SourceReference

    item_id: str = field(default_factory=generate_id)
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Observation:
    rule_id: str
    category: str
    severity: str
    title: str
    description: str

    expected_value: Any = None
    actual_value: Any = None
    difference: Optional[float] = None

    evidence: list[SourceReference] = field(
        default_factory=list
    )

    review_status: str = "PENDING"
    observation_id: str = field(
        default_factory=generate_id
    )

    standard_reference: Optional[str] = None
    remarks: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class DocumentData:
    document_name: str
    document_type: str

    facts: list[ExtractedFact] = field(
        default_factory=list
    )

    boq_items: list[BOQItem] = field(
        default_factory=list
    )

    text_chunks: list[dict] = field(
        default_factory=list
    )

    extraction_warnings: list[str] = field(
        default_factory=list
    )

    document_id: str = field(
        default_factory=generate_id
    )

    schema_version: str = SCHEMA_VERSION

    def to_dict(self) -> dict:
        return asdict(self)
