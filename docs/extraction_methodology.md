# DPR Insight AI - Extraction, Vision & Normalization Methodology

## 1. Supported Formats
- **PDF (`.pdf`)**: Digital text extraction via PyMuPDF (`pymupdf`), selective OCR via Tesseract (`pytesseract`) + Pillow preprocessing, and table extraction via `pdfplumber`.
- **Excel (`.xlsx`, `.xlsm`)**: Streaming read-only extraction via `openpyxl` (`data_only=True`).
- **Unsupported formats** (e.g., `.kmz`, `.pptx`): Rejected with an explicit `ValueError`.

## 2. Extraction Pipeline (`core/extraction.py`)
- **PDF Text**: Extracts text page-by-page with 1-based `page_number` and unique `chunk_id` (`<doc>-P<page>`).
- **Selective Scanned PDF OCR**: Pages with `< 30` digital characters are rendered at 200 DPI, converted to grayscale with `ImageOps.autocontrast`, and processed via `pytesseract` (capped at `MAX_OCR_PAGES = 20` per PDF for 8 GB RAM safety). Degrades gracefully with a warning if Tesseract is unavailable.
- **PDF Tables**: Detects tables per page via `pdfplumber`, removes empty rows, and stores 1-based page and table references (`Page X, Table Y`). Table extraction is skipped for `DRAWING` documents to avoid stalling on vector linework.
- **Excel Workbooks**: Streams rows via `openpyxl` with a 200-row consecutive-blank guard and 10,000-row sheet cap to prevent memory exhaustion on large trailing-empty sheets (e.g., `HCR` with ~1.04M formatted rows in `Curve Reports NH-753B.xlsx`). Preserves `sheet_name` and 1-based `row_number`.

## 3. Drawing Inspection & Parameter Extraction (`core/vision.py`)
- Identifies drawing pages via embedded image count, drawing keywords, and low-text signals; renders 150 DPI PNG previews for UI review.
- Extracts provisional callouts (`carriageway_width`, `shoulder_width`, `design_speed`, `number_of_lanes`, chainages, scales) from PDF text layers or selective OCR with explicit confidence (`0.8` digital, `0.5` OCR) and `SourceReference` evidence.
- Never treats uncertain OCR as verified engineering geometry.

## 4. Normalization & Evidence Mapping (`core/normalization.py`)
- **BOQ Mapping**: Scans up to 40 header rows in Excel and 5 rows in PDF tables using header aliases (`item_code`, `description`, `unit`, `quantity`, `rate`, `amount`).
- **Totals & Missing Values**: Excludes `Sub-Total`, `Total`, and `Grand Total` rows from `BOQItem` lists; captures explicit `Grand Total` amounts as `boq_total` `ExtractedFact`s without fabricating `scope_complete=True`. Preserves missing numeric cells as `None` via `core.numeric_utils.numeric_value`.
- **Priority Facts**: Extracts `project_name`, `project_length`, `completion_period`, `number_of_lanes`, `carriageway_width`, `design_speed`, `start_chainage`, and `end_chainage` from `PDF_TEXT` chunks.

## 5. Known Limitations
- **Excel Formulas**: `openpyxl(..., data_only=True)` reads cached formula results; formulas without cached values evaluate to `None`.
- **Large Drawing PDFs (>200 MB)**: Exceed Streamlit's default upload limit; use compact drawing PDFs (e.g., `NH 753B TCS -02-09-2026.pdf`) for UI workflows.
