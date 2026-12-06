# DPR Insight AI

### Extract. Verify. Validate.

**Intelligent Highway DPR Validation & Compliance System**

DPR Insight AI is a Python and Streamlit platform designed to assist engineers in reviewing Detailed Project Reports (DPRs) for highway infrastructure projects.

It extracts structured data from PDFs and Excel workbooks, runs deterministic validation rules, links every observation to source evidence, supports human review, and exports traceable CSV and PDF reports.

## Problem Statement

Highway DPRs contain large volumes of technical information spread across reports, schedules, drawings, tables, and Bills of Quantities (BOQs).

Manually reviewing these documents is time-consuming and makes it difficult to catch missing parameters, BOQ arithmetic mismatches, duplicate entries, and cross-document inconsistencies.

DPR Insight AI structures this review workflow with deterministic checks and page/sheet/row-level evidence.

## Architecture & Data Flow

```text
Uploaded PDF / XLSX Files (pages/1_Upload.py)
    -> Document Extraction (core/extraction.py: PyMuPDF, pdfplumber, OpenPyXL)
    -> Normalization (core/normalization.py: ExtractedFact, BOQItem, SourceReference)
    -> Shared Contract (core/schemas.py: DocumentData)
    -> Deterministic Validation Engine (core/validation.py + rules/)
    -> Evidence-Linked Observations (pages/2_Validation.py, pages/3_BOQ_Analysis.py)
    -> Drawing Inspection & Retrieval (core/vision.py, pages/4_Drawing_Analysis.py, pages/5_AI_Assistant.py)
    -> CSV & PDF Reports (core/reporting.py, pages/6_Reports.py)
```

## Implemented Features

- **Multi-Document Upload (`pages/1_Upload.py`):** Batch PDF, XLSX, and XLSM uploads with document-type classification (`DPR`, `BOQ`, `TECHNICAL_SCHEDULE`, `DRAWING`, `ESTIMATE`, `SPECIFICATION`, `OTHER`).
- **PDF & Excel Extraction (`core/extraction.py`):** Page-wise PDF text (`PyMuPDF`), PDF table detection (`pdfplumber`), and memory-safe streaming Excel extraction (`OpenPyXL`) with blank-row guards.
- **Normalization & Evidence Mapping (`core/normalization.py`):** Priority project/geometry fact extraction, BOQ line-item mapping, subtotal/grand-total filtering, and `SourceReference` tracking (page, table, sheet, row, excerpt).
- **Deterministic Validation (`core/validation.py`, `rules/`):** 13 prototype checks (`VAL-001` to `VAL-013`) covering missing project info, BOQ numeric/unit/arithmetic/duplicate/total checks, cross-document consistency, and chainage validation.
- **Validation Dashboard & Human Review (`pages/2_Validation.py`):** Severity/category/rule filters, evidence viewer, and persistent human review status (`PENDING`, `ACCEPTED`, `REJECTED`, `RESOLVED`) with reviewer remarks.
- **BOQ Analysis (`pages/3_BOQ_Analysis.py`):** Line-item explorer, stated vs. calculated (`quantity × rate`) comparison, and BOQ mismatch/total summaries.
- **Drawing Analysis (`core/vision.py`, `pages/4_Drawing_Analysis.py`):** Drawing page detection, PNG page previews, and digital text-layer callout extraction (dimensions, chainages, scales).
- **AI Assistant (`pages/5_AI_Assistant.py`):** Retrieval-only keyword search with source citations (ready to connect to `core/rag.py` once integrated).
- **Downloadable Reports (`core/reporting.py`, `pages/6_Reports.py`):** Filtered CSV and multi-page PDF validation reports with evidence references and review notes.

## Technology Stack

| Component | Technology |
|---|---|
| Language | Python 3 |
| User Interface | Streamlit |
| PDF Extraction & Rendering | PyMuPDF, pdfplumber |
| Excel & Data Processing | OpenPyXL, Pandas |
| PDF & CSV Reporting | PyMuPDF (`Story`), Python `csv` |
| Testing | `unittest` (121 tests) |
| RAG Backend | `core/rag.py` (pending integration) |

## Project Structure

```text
report-insight/
├── app.py                        # Home dashboard with live session metrics
├── core/
│   ├── schemas.py                # Shared dataclasses (DocumentData, ExtractedFact, BOQItem, Observation)
│   ├── extraction.py             # PDF & Excel extraction
│   ├── normalization.py          # Fact & BOQ normalization
│   ├── validation.py             # Deterministic validation engine
│   ├── numeric_utils.py          # Indian/international numeric parsing
│   ├── unit_utils.py             # Unit normalization & conversion
│   ├── chainage_utils.py         # Chainage parsing & distance checks
│   ├── vision.py                 # Drawing page inspection & rendering
│   ├── reporting.py              # CSV & PDF report generation
│   └── rag.py                    # RAG backend placeholder (pending integration)
├── rules/                        # BOQ, chainage, and rule registry definitions
├── pages/                        # 6-page Streamlit multipage application
├── scripts/inspect_samples.py    # Local sanitized sample folder inspector
├── docs/                         # Architecture, schema, validation rules, sample inventory, methodology
└── tests/                        # Unit & integration test suite (121 tests)
```

## Project Status

**Core integration complete on `feature/extraction-dashboard` (pending PR review into `main`).**

- **Verified:** `121` unit tests passing; end-to-end upload-to-extraction-to-validation-to-report pipeline verified on representative NH-753B DPR, Schedule A, and Cost Estimate files.
- **Pending / Optional:** `core/rag.py` generative RAG integration; Tesseract OCR for raster-only scanned PDFs.

## Running the Project

### 1. Create and activate a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate        # macOS/Linux
# .venv\Scripts\Activate.ps1     # Windows PowerShell
```

### 2. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 3. Run unit tests

```bash
python -m unittest discover -s tests -v
```

### 4. Start the application

```bash
python -m streamlit run app.py
```

## Sample Document Inventory

Run the local inspection script against your local sample directory:

```bash
python scripts/inspect_samples.py "PATH_TO_SAMPLE_FOLDER"
```

## Important Note

Sample DPR documents and other potentially confidential project data must not be committed to this repository. Use authorized sample documents locally and follow applicable data confidentiality requirements.

## Team

Developed by a two-member team for **NHAI Innovation Hackathon 8.0**.
