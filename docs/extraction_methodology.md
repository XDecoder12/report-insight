# DPR Insight AI - Extraction & Normalization Methodology

## 1. Supported Formats
- **PDF (`.pdf`)**: Digital text extraction via PyMuPDF (`pymupdf`) and table extraction via `pdfplumber`.
- **Excel (`.xlsx`, `.xlsm`)**: Streaming read-only extraction via `openpyxl` (`data_only=True`).
- **Unsupported formats** (e.g., `.kmz`, `.pptx`): Rejected with an explicit `ValueError`.

## 2. Extraction Pipeline (`core/extraction.py`)
- **PDF Text**: Extracts text page-by-page with 1-based `page_number` and unique `chunk_id` (`<doc>-P<page>`). Pages with `< 30` characters trigger an extraction warning.
- **PDF Tables**: Detects tables per page via `pdfplumber`, removes empty rows, and stores 1-based page and table references (`Page X, Table Y`). Table extraction is skipped for `DRAWING` documents to avoid stalling on vector linework.
- **Excel Workbooks**: Streams rows via `openpyxl` with a 200-row consecutive-blank guard and 10,000-row sheet cap to prevent memory exhaustion on large trailing-empty sheets (e.g., `HCR` with ~1.04M formatted rows in `Curve Reports NH-753B.xlsx`). Preserves `sheet_name` and 1-based `row_number`.

## 3. Normalization & Evidence Mapping (`core/normalization.py`)
- **BOQ Mapping**: Scans up to 40 header rows in Excel and 5 rows in PDF tables using header aliases (`item_code`, `description`, `unit`, `quantity`, `rate`, `amount`).
- **Totals & Missing Values**: Excludes `Sub-Total`, `Total`, and `Grand Total` rows from `BOQItem` lists; captures explicit `Grand Total` amounts as `boq_total` `ExtractedFact`s without fabricating `scope_complete=True`. Preserves missing numeric cells as `None` via `core.numeric_utils.numeric_value`.
- **Priority Facts**: Extracts `project_name`, `project_length`, `completion_period`, `number_of_lanes`, `carriageway_width`, `design_speed`, `start_chainage`, and `end_chainage` from `PDF_TEXT` chunks.
- **Source References**: Every `ExtractedFact` and `BOQItem` carries a `SourceReference` with filename, page/table or sheet/row, and a source `excerpt`.

## 4. Known Limitations
- **Scanned PDFs / OCR**: Native OCR (`pytesseract`/Tesseract) is not enabled by default; low-text pages are flagged in `extraction_warnings`. Representative NH-753B DPR and Schedule A–D documents are digital text.
- **Excel Formulas**: `openpyxl(..., data_only=True)` reads cached formula results; formulas without cached values evaluate to `None`.
- **Large Drawing PDFs (>200 MB)**: Exceed Streamlit's default upload limit; use compact drawing PDFs (e.g., `NH 753B TCS -02-09-2026.pdf`) for UI workflows.
