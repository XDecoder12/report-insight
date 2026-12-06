<div align="center">

# DPR Pariksha

### Extract. Verify. Validate.

*Evidence-Linked Highway Detailed Project Report (DPR) Validation & Audit Portal — NHAI Innovation Hackathon 8.0*

[[https://img.shields.io/badge/Live%20Portal-Open%20App-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white]](https://dpr-pariksha.streamlit.app/)
[[https://img.shields.io/badge/Demo%20Video-Watch%20on%20YouTube-FF0000?style=for-the-badge&logo=youtube&logoColor=white]](https://youtu.be/NCZAxGAOnfM)
[[https://img.shields.io/badge/Proposal%20%26%20Docs-View%20PDF-102B45?style=for-the-badge&logo=adobeacrobatreader&logoColor=white]](docs/DPR_Pariksha_Proposal.pdf)
[[https://img.shields.io/badge/Unit%20Tests-169%20Passing-2EA44F?style=for-the-badge]](#testing--verification)

</div>

**DPR Pariksha** enables engineers and reviewers to upload DPR PDFs, Technical Schedules, BOQ Excel workbooks, and Drawings to run automated consistency checks with page/sheet/row-level evidence.

---

## What Problem Are We Solving?

Highway Detailed Project Reports (DPRs) span hundreds of PDF pages and multi-sheet Excel workbooks across Main Reports, Schedules A–D, Cost Estimates, and Drawings. Manual review is slow and error-prone, making it hard to catch:
- **Missing mandatory project fields** (`project_name`, `project_length`, `completion_period`)
- **BOQ arithmetic & data errors** (`quantity x rate != amount`, missing units, or duplicate line items)
- **Cross-document inconsistencies** (e.g., lane count or carriageway width differing between Main DPR, Schedules, and Drawings)
- **Chainage & length mismatches** across sections

**DPR Pariksha** automates extraction, normalization, deterministic validation, local evidence retrieval, and traceable reporting while keeping human engineers in control of every final decision.

---

## System Architecture

```text
+-----------------------------------------------------------------------------+
|                        STREAMLIT MULTIPAGE PORTAL (app.py)                  |
|  Home | 1.Upload | 2.Validation | 3.BOQ | 4.Drawings | 5.AI Search | 6.PDF  |
+--------------------------------------+--------------------------------------+
                                       |
          +----------------------------+----------------------------+
          v                                                         v
+-----------------------------+                       +-----------------------------+
|  EXTRACTION & VISION LAYER  |                       |    LOCAL HYBRID RAG LAYER   |
|  core/extraction.py         |                       |    core/rag.py              |
|  - PyMuPDF (digital text)   |                       |  - Word-overlap chunking    |
|  - pdfplumber (PDF tables)  |                       |  - all-MiniLM-L6-v2 CPU     |
|  - OpenPyXL (streaming XLSX)|                       |  - FAISS IndexFlatIP        |
|  - Tesseract + Pillow (OCR) |                       |  - Keyword + Semantic fusion|
|  core/vision.py             |                       |  - Insufficient-evidence    |
|  - Drawing page preview     |                       |    abstention               |
+--------------+--------------+                       +--------------+--------------+
               |                                                     |
               v                                                     |
+-----------------------------+                                      |
|  NORMALIZATION & CONTRACT   |                                      |
|  core/normalization.py      |                                      |
|  core/schemas.py (v1.0)     |                                      |
|  -> DocumentData            |                                      |
|     - ExtractedFact[]       |                                      |
|     - BOQItem[]             |                                      |
|     - text_chunks[]         |                                      |
+--------------+--------------+                                      |
               |                                                     |
               v                                                     |
+-----------------------------+                                      |
|  DETERMINISTIC VALIDATION   |                                      |
|  core/validation.py         |                                      |
|  core/numeric_utils.py      |                                      |
|  core/unit_utils.py         |                                      |
|  core/chainage_utils.py     |                                      |
|  rules/ (VAL-001..VAL-013)  |                                      |
|  -> Observation[] + Evidence|                                      |
+--------------+--------------+                                      |
               |                                                     |
               +-----------------------+-----------------------------+
                                       v
+-----------------------------------------------------------------------------+
|                HUMAN REVIEW & TRACEABLE REPORTING (core/reporting.py)       |
|  - Persistent review status (PENDING / ACCEPTED / REJECTED / RESOLVED)      |
|  - Filtered CSV export & multi-page PDF report (Executive Summary + Rules)  |
+-----------------------------------------------------------------------------+
```

---

## How to Use DPR Pariksha

### Option 1: Use the Deployed Web Portal (No Installation Required)
1. Open **[https://dpr-pariksha.streamlit.app/](https://dpr-pariksha.streamlit.app/)**.
2. Go to **1. Upload**, upload your `.pdf`, `.xlsx`, or `.xlsm` documents, select each document type (`DPR`, `BOQ`, `TECHNICAL_SCHEDULE`, `DRAWING`, `ESTIMATE`), and click **Extract and Process Documents**.
3. Follow the numbered workflow in the sidebar:
   - **2. Validation:** Review triggered observations, use **Quick Focus** filters, inspect exact page/sheet/row excerpts, and save **Human Review Decisions** (`ACCEPTED`, `REJECTED`, `RESOLVED`) with remarks.
   - **3. BOQ Analysis:** Inspect normalized line items, compare stated vs. calculated (`quantity x rate`) totals, and filter arithmetic mismatches or duplicates.
   - **4. Drawing Analysis:** Upload a drawing PDF (e.g., Typical Cross Section) to render PNG previews, extract dimension/chainage callouts, and push drawing facts into cross-document validation.
   - **5. AI Assistant:** Build the local FAISS index and ask questions across your uploaded documents with exact source citations.
   - **6. Reports:** Filter by severity, review status, or rule ID and download **CSV** or **PDF** audit reports.

*(Cloud tip: On the free-tier hosted portal, use compact PDFs/workbooks under 200 MB rather than huge raw drawing archives.)*

### Option 2: Run Locally

```bash
# 1. Clone the repository
git clone [https://github.com/XDecoder12/report-insight.git](https://github.com/XDecoder12/report-insight.git)
cd report-insight

# 2. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate          # macOS/Linux
# .venv\Scripts\Activate.ps1       # Windows PowerShell

# 3. Install dependencies
python -m pip install -r requirements.txt

# 4. (Optional) Enable scanned PDF OCR on macOS / Ubuntu
brew install tesseract             # macOS
# sudo apt-get install tesseract-ocr

# 5. Start the application
python -m streamlit run app.py
```

---

## Implementation Breakdown

| Module | File(s) | Implementation Details |
|---|---|---|
| **Portal & Navigation** | `app.py`, `core/ui.py` | Live KPI cards, 6-step workflow launcher, numbered sidebar, Apple Silicon OpenMP defaults |
| **Document Ingestion** | `pages/1_Upload.py`, `core/extraction.py` | Multi-file PDF/XLSX/XLSM upload, selective 200-DPI Tesseract OCR (`< 30` chars/page, 20-page cap), streaming Excel with blank-row guard |
| **Normalization** | `core/normalization.py` | Priority project/geometry fact extraction, BOQ header alias mapping, Subtotal/Grand Total exclusion, Indian currency parsing |
| **Validation Engine** | `pages/2_Validation.py`, `core/validation.py`, `rules/` | 13 deterministic rules (`VAL-001`–`VAL-013`), Quick Focus presets, Rule/Severity charts, Evidence Viewer, persistent Human Review |
| **BOQ Analysis** | `pages/3_BOQ_Analysis.py` | Line-item explorer, stated vs. calculated (`quantity x rate`) comparison, arithmetic/duplicate/total summaries |
| **Drawing Analysis** | `pages/4_Drawing_Analysis.py`, `core/vision.py` | Drawing page detection, 150-DPI PNG previews, text-layer/OCR parameter extraction, cross-document validation push |
| **Hybrid RAG Search** | `pages/5_AI_Assistant.py`, `core/rag.py` | Local FAISS (`all-MiniLM-L6-v2`) + keyword fusion with exact citations and insufficient-evidence abstention |
| **Reports & Export** | `pages/6_Reports.py`, `core/reporting.py` | Filtered CSV and multi-page PDF reports (Executive Summary, Rule Breakdown, Key Facts, Evidence, Remarks) |

### Deterministic Rule Coverage (`VAL-001` to `VAL-013`)

| Rule IDs | Scope | Checks Performed |
|---|---|---|
| `VAL-001` | Project Completeness | Flags missing `project_name`, `project_length`, or `completion_period` in DPRs |
| `VAL-002`, `VAL-004`, `VAL-005` | BOQ Line Items | Missing numeric values, `quantity x rate != amount` (INR 0.01 tolerance), missing units |
| `VAL-003`, `VAL-008`, `VAL-009` | BOQ Integrity | Potential duplicate BOQ rows, BOQ total reconciliation, incomplete BOQ verification |
| `VAL-006`, `VAL-007` | Cross-Document | Unit-normalized comparison of `project_length`, `number_of_lanes`, `carriageway_width`, `design_speed` |
| `VAL-010` – `VAL-013` | Chainage | Chainage format, sequence monotonicity, chainage-derived length mismatch (1 m tolerance), continuity |

---

## Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend / Portal** | Streamlit (Multipage UI) |
| **Language & Data** | Python 3.10+, Pandas, NumPy |
| **PDF & Table Extraction** | PyMuPDF (`pymupdf`), `pdfplumber` |
| **Excel Processing** | OpenPyXL (`read_only` streaming) |
| **OCR & Vision** | Tesseract (`pytesseract`), Pillow (`ImageOps`) |
| **Semantic & Hybrid RAG** | `sentence-transformers` (`all-MiniLM-L6-v2`), FAISS (`faiss-cpu`) |
| **Reporting** | PyMuPDF `Story` (PDF), Python `csv` (CSV) |
| **Deployment** | Streamlit Community Cloud (`packages.txt`, `.streamlit/config.toml`) |
| **Testing** | Python `unittest` (169 tests) |

---

## Repository Structure

```text
report-insight/
├── app.py                        # Home dashboard & OpenMP runtime defaults
├── packages.txt                  # System packages for Streamlit Cloud (tesseract-ocr)
├── requirements.txt              # Python dependencies
├── .streamlit/config.toml        # Server upload limit & custom sidebar navigation
├── core/
│   ├── schemas.py                # Shared dataclasses (v1.0 contract)
│   ├── ui.py                     # Shared numbered sidebar & session status
│   ├── extraction.py             # PDF, selective OCR & streaming Excel extraction
│   ├── normalization.py          # Fact & BOQ normalization
│   ├── validation.py             # Deterministic validation engine
│   ├── numeric_utils.py          # Indian/international numeric parsing
│   ├── unit_utils.py             # Unit normalization & conversion
│   ├── chainage_utils.py         # Chainage parsing & distance checks
│   ├── vision.py                 # Drawing page inspection, OCR & PNG rendering
│   ├── reporting.py              # CSV & PDF report generation
│   └── rag.py                    # Chunking, MiniLM embeddings, FAISS & hybrid search
├── rules/                        # BOQ, chainage & rule registry definitions
├── pages/                        # 6-page Streamlit multipage UI (1_Upload .. 6_Reports)
├── scripts/                      # Sample folder inspector & semantic search CLI
├── docs/                         # Architecture, schema, rules, sample inventory, methodology
└── tests/                        # 169 unit & integration tests
```

---

## Testing & Verification

```bash
python -m unittest discover -s tests -v
```

- **Unit & Integration Suite:** `169` tests passing (`schemas`, `extraction`, `normalization`, `vision`, `reporting`, `validation`, `boq_rules`, `chainage_rules`, `numeric_utils`, `unit_utils`, `rag`, `vector_store`, `hybrid_search`, `regression`).
- **Real-Document Verification:** Tested end-to-end against representative **NH-753B** DPR, Schedule A, Cost Estimate, and Typical Cross Section (TCS) documents.

---

## Scope, Limitations & Confidentiality

- **Advisory Prototype:** Validation rules are deterministic prototype checks supporting human engineering appraisal, not certified IRC/MoRTH compliance audits.
- **No External LLM Calls:** Document Q&A uses local embeddings (`all-MiniLM-L6-v2`) + FAISS + keyword fusion and abstains when supporting evidence is absent.
- **Data Privacy:** Sample DPR documents, outputs, and confidential project files are never committed to this repository.

---

## Team

Built by a two-member engineering team for **NHAI Innovation Hackathon 8.0**.
