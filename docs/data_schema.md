
# DPR Insight AI - Common Data Schema

## Schema Version: 1.0

## 1. Purpose

This document defines the common data contract between
the document extraction, validation, RAG, reporting
and Streamlit modules.

The schema is implemented in core/schemas.py.

Both team members must follow this schema to ensure
independent development and seamless integration.

## 2. Data Flow

Original DPR Documents
    -> Extraction Engine
    -> DocumentData
    -> Validation Engine
    -> Observations
    -> Streamlit Dashboard and Reports

## 3. SourceReference

Identifies the original source of extracted information.

| Field | Type | Description |
|---|---|---|
| document_name | str | Original filename |
| page_number | int or None | PDF page, starting from 1 |
| table_reference | str or None | Table identifier |
| sheet_name | str or None | Excel worksheet |
| row_number | int or None | Original Excel row, starting from 1 |
| excerpt | str or None | Supporting source text |

## 4. ExtractedFact

Stores an individual technical or project-related fact.

| Field | Type | Description |
|---|---|---|
| fact_id | str | Automatically generated unique ID |
| field_name | str | Normalized parameter name |
| value | Any | Extracted JSON-compatible value |
| category | str | Technical category |
| unit | str or None | Measurement unit |
| source | SourceReference | Original evidence |
| confidence | float or None | Extraction confidence, 0 to 1 |
| metadata | dict | Additional information |

### Proposed Standard Field Names

- project_name
- project_length
- start_chainage
- end_chainage
- carriageway_width
- shoulder_width
- number_of_lanes
- pavement_thickness
- design_speed
- estimated_project_cost
- completion_period
- structure_count

These names may be extended after reviewing sample DPRs.

### Suggested Categories

- PROJECT
- TECHNICAL
- GEOMETRY
- PAVEMENT
- STRUCTURE
- FINANCIAL
- SAFETY
- DRAWING

## 5. BOQItem

Stores an individual Bill of Quantities line item.

| Field | Type |
|---|---|
| item_id | str |
| item_code | str |
| description | str |
| unit | str or None |
| quantity | float or None |
| rate | float or None |
| amount | float or None |
| source | SourceReference |
| metadata | dict |

Quantity, rate and amount should be normalized numbers.

Missing numeric values must be represented as None,
not zero.

The amount represents the value stated in the source
document, not a recalculated value.

## 6. Observation

Stores an individual validation result.

| Field | Type |
|---|---|
| observation_id | str |
| rule_id | str |
| category | str |
| severity | str |
| title | str |
| description | str |
| expected_value | Any |
| actual_value | Any |
| difference | float or None |
| evidence | list[SourceReference] |
| review_status | str |
| standard_reference | str or None |
| remarks | str |

### Severity Levels

- CRITICAL
- HIGH
- MEDIUM
- LOW
- INFO

### Human Review Status

- PENDING
- ACCEPTED
- REJECTED
- RESOLVED

Multiple source references must be provided when
an observation involves cross-document comparison.

## 7. DocumentData

Represents the structured output of one uploaded document.

| Field | Type |
|---|---|
| document_id | str |
| document_name | str |
| document_type | str |
| facts | list[ExtractedFact] |
| boq_items | list[BOQItem] |
| text_chunks | list[dict] |
| extraction_warnings | list[str] |
| schema_version | str |

### Suggested Document Types

- DPR
- BOQ
- TECHNICAL_SCHEDULE
- DRAWING
- ESTIMATE
- SPECIFICATION
- OTHER

## 8. Module Interfaces

### Extraction Engine

extract_document(file) -> DocumentData

### Validation Engine

validate_documents(
    documents: list[DocumentData]
) -> list[Observation]

### RAG Engine

Receives text chunks from DocumentData objects.

Each text chunk should include:

- text
- document_name
- page_number
- chunk_id

### Reporting Engine

Receives a list of Observation objects and generates
downloadable reports.

## 9. General Rules

1. Do not silently replace missing data with zero.
2. Preserve the original document name.
3. PDF page numbers are one-based.
4. Preserve source evidence for extracted information.
5. Normalize field names consistently.
6. Normalize units before comparing values.
7. Do not invent missing technical information.
8. Distinguish extraction failure from confirmed
   absence of information.
9. Do not modify shared schema without mutual agreement.
10. Use to_dict() for serialization.
11. Only apply compliance rules with verified references.
12. Use JSON-compatible values in serialized output.
13. Do not compare unrelated project sections or items.

## 10. Responsibilities

Windows Member:
- Schema implementation
- Validation engine
- Validation rules
- RAG engine

MacBook Member:
- Document extraction
- Normalization
- Streamlit application
- Drawing analysis
- Reporting

## 11. Schema Change Policy

Any changes to the common schema must be discussed
and communicated to both members before implementation.

## 12. Current Limitations

The schema has passed initial unit tests.

Its suitability for actual NHAI sample documents
must be confirmed during integration testing.
