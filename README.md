# DPR Insight AI

### Extract. Verify. Validate.

**Intelligent Highway DPR Validation & Compliance System**

DPR Insight AI is a Python and Streamlit platform designed to assist engineers in reviewing Detailed Project Reports (DPRs) for highway infrastructure projects.

It extracts structured data from PDFs and Excel workbooks, runs deterministic validation rules, links every observation to source evidence, supports human review, enables local hybrid semantic/keyword retrieval, and exports traceable CSV and PDF reports.

## Problem Statement

Highway DPRs contain large volumes of technical information spread across reports, schedules, drawings, tables, and Bills of Quantities (BOQs).

Manually reviewing these documents is time-consuming and makes it difficult to catch missing parameters, BOQ arithmetic mismatches, duplicate entries, and cross-document inconsistencies.

DPR Insight AI structures this review workflow with deterministic checks, local evidence retrieval, and page/sheet/row-level citations.

## Architecture & Data Flow

```text
Uploaded PDF / XLSX Files (pages/1_Upload.py)
    -> Document Extraction (core/extraction.py: PyMuPDF, selective Tesseract OCR, pdfplumber, OpenPyXL)
    -> Normalization (core/normalization.py: ExtractedFact, BOQItem, SourceReference)
    -> Shared Contract (core/schemas.py: DocumentData)
    -> Deterministic Validation Engine (core/validation.py + rules/)
    -> Evidence-Linked Observations (pages/2_Validation.py, pages/3_BOQ_Analysis.py)
    -> Drawing Inspection & Consistency (core/vision.py, pages/4_Drawing_Analysis.py)
    -> Local Hybrid RAG Retrieval (core/rag.py: FAISS + MiniLM + keyword search, pages/5_AI_Assistant.py)
    -> CSV & PDF Reports (core/reporting.py, pages/6_Reports.py)
```

## Implemented Features

- **Multi-Document Upload (`pages/1_Upload.py`):** Batch PDF, XLSX, and XLSM uploads with document-type classification (`DPR`, `BOQ`, `TECHNICAL_SCHEDULE`, `DRAWING`, `ESTIMATE`, `SPECIFICATION`, `OTHER`).
- **PDF, OCR & Excel Extraction (`core/extraction.py`):** Page-wise PDF text (`PyMuPDF`), selective Tesseract OCR with Pillow preprocessing for scanned/low-text pages, PDF table detection (`pdfplumber`), and memory-safe streaming Excel extraction (`OpenPyXL`) with blank-row guards.
- **Normalization & Evidence Mapping (`core/normalization.py`):** Priority project/geometry fact extraction, BOQ line-item mapping, subtotal/grand-total filtering, and `SourceReference` tracking (page, table, sheet, row, excerpt).
- **Deterministic Validation (`core/validation.py`, `rules/`):** 13 prototype checks (`VAL-001` to `VAL-013`) covering missing project info, BOQ numeric/unit/arithmetic/duplicate/total checks, cross-document consistency, and chainage validation.
- **Validation Dashboard & Human Review (`pages/2_Validation.py`):** Quick focus presets, Rule/Severity distribution charts, evidence viewer, and persistent human review status (`PENDING`, `ACCEPTED`, `REJECTED`, `RESOLVED`) with reviewer remarks.
- **BOQ Analysis (`pages/3_BOQ_Analysis.py`):** Line-item explorer, stated vs. calculated (`quantity × rate`) comparison, and BOQ mismatch/total summaries.
- **Drawing Analysis (`core/vision.py`, `pages/4_Drawing_Analysis.py`):** Drawing page detection, PNG page previews, selective OCR/text-layer callout extraction, and cross-document consistency integration into `validate_documents`.
- **AI Document Assistant (`core/rag.py`, `pages/5_AI_Assistant.py`):** Local hybrid retrieval (`FAISS` + `sentence-transformers/all-MiniLM-L6-v2` + keyword search) with exact source citations and insufficient-evidence abstention (no external LLM calls).
- **Downloadable Reports (`core/reporting.py`, `pages/6_Reports.py`):** Filtered CSV and multi-page PDF validation reports with executive summary, rule breakdown, key extracted facts, evidence references, and review notes.

## Technology Stack

| Component | Technology |
|---|---|
| Language | Python 3 |
| User Interface | Streamlit |
| PDF Extraction & Rendering | PyMuPDF, pdfplumber |
| OCR & Image Preprocessing | Tesseract (`pytesseract`), Pillow |
| Excel & Data Processing | OpenPyXL, Pandas, NumPy |
| Semantic & Hybrid Retrieval | FAISS (`faiss-cpu`), `sentence-transformers` (`all-MiniLM-L6-v2`) |
| PDF & CSV Reporting | PyMuPDF (`Story`), Python `csv` |
| Testing | `unittest` (169 tests) |

## Project Structure

```text
report-insight/
├── app.py                        # Home dashboard with live session metrics & macOS OpenMP defaults
├── core/
│   ├── schemas.py                # Shared dataclasses (DocumentData, ExtractedFact, BOQItem, Observation)
│   ├── extraction.py             # PDF, selective OCR & Excel extraction
│   ├── normalization.py          # Fact & BOQ normalization
│   ├── validation.py             # Deterministic validation engine
│   ├── numeric_utils.py          # Indian/international numeric parsing
│   ├── unit_utils.py             # Unit normalization & conversion
│   ├── chainage_utils.py         # Chainage parsing & distance checks
│   ├── vision.py                 # Drawing page inspection, OCR & rendering
│   ├── reporting.py              # CSV & PDF report generation
│   └── rag.py                    # Local chunking, embeddings, FAISS & hybrid search
├── rules/                        # BOQ, chainage, and rule registry definitions
├── pages/                        # 6-page Streamlit multipage application
├── scripts/                      # Sample folder inspector & semantic search test script
├── docs/                         # Architecture, schema, validation rules, sample inventory, methodology
└── tests/                        # Unit & integration test suite (169 tests)
```

## Project Status

**Integrated & verified on `main`.**

- **Verified:** `169` unit tests passing; all 7 application screens and end-to-end upload-to-extraction-to-validation-to-RAG-to-report workflows verified on representative NH-753B DPR, Schedule A, Cost Estimate, and TCS Drawing files.
- **Scope Note:** Validation rules are deterministic prototype checks supporting human engineering review, not certified IRC/MoRTH compliance audits. Retrieval is strictly local and citation-based without external LLM generation.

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

*(Optional for scanned PDF OCR on macOS: `brew install tesseract`. Extraction and drawing inspection degrade gracefully if Tesseract is not installed.)*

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
