# DPR Sample Document Inventory (Sanitized)

**Dataset:** NH-753B (Sagbara–Netrang)  
**Total Files:** 15 (680.69 MB)  
**File Types:** `.pdf` (11), `.xlsx` (2), `.pptx` (1), `.kmz` (1)

## Inventory Summary

| # | Relative Path | Type | Size (MB) | Structure | Extraction Difficulty |
|---|---|---|---:|---|---|
| 1 | `PATSC Documents/Cost Estimate - Road works (R4) (15.09.2026).xlsx` | XLSX | 2.43 | 74 sheets (RECAP HAM/EPC, Normative, Abs/Mes, Summary Str.) | LOW |
| 2 | `Plan & Profile & Alignment Data/Curve Reports NH-753B.xlsx` | XLSX | 5.77 | 10 sheets (`HCR` has ~1.04M trailing rows) | LOW (needs empty-row guard) |
| 3 | `Plan & Profile & Alignment Data/Netrang Road Furniture Drawing.pdf` | PDF | 280.37 | 58 pages (57 text, 1 low-text, 57 image) | MEDIUM (large file) |
| 4 | `Reports/NH 753B - Pavement Design Report.pdf` | PDF | 6.64 | 133 pages (128 text, 5 low-text, 20 image) | MEDIUM |
| 5 | `Plan & Profile & Alignment Data/NH 753B - Plan & Profile.pdf` | PDF | 355.75 | 83 pages (81 text, 2 low-text, 81 image) | MEDIUM (large file) |
| 6 | `Reports/NH 753B Draft DPR (Main Report)-R1.pdf` | PDF | 5.59 | 77 pages (77 text, 0 low-text, 26 image) | LOW |
| 7 | `Typical Cross Sections/NH 753B TCS -02-09-2026.pdf` | PDF | 4.64 | 20 pages (19 text, 1 low-text, 19 image) | MEDIUM (representative drawing) |
| 8 | `Reports/NH 753B Traffic Survey Report.pdf` | PDF | 9.20 | 158 pages (157 text, 1 low-text, 24 image) | MEDIUM |
| 9 | `Plan & Profile & Alignment Data/NH-753B Alignment R11.kmz` | KMZ | 0.26 | Geospatial alignment | Unsupported (out of scope) |
| 10 | `PATSC Documents/PATSC PPT (NH-753B) Netrang-Sagbara (R02).pptx` | PPTX | 6.80 | Presentation deck | Unsupported (out of scope) |
| 11 | `Technical Schedules (PDF Files)/Schedule A (NH-753B).pdf` | PDF | 0.80 | 19 pages (19 text, 0 low-text) | LOW |
| 12 | `Technical Schedules (PDF Files)/Schedule B (NH-753B).pdf` | PDF | 1.49 | 61 pages (61 text, 0 low-text) | LOW |
| 13 | `Technical Schedules (PDF Files)/Schedule C (NH-753B).pdf` | PDF | 0.52 | 24 pages (24 text, 0 low-text) | LOW |
| 14 | `Technical Schedules (PDF Files)/Schedule D (NH-753B).pdf` | PDF | 0.26 | 12 pages (12 text, 0 low-text) | LOW |
| 15 | `Typical Cross Sections/TCS Schedule NH-753B (02-09-2026).pdf` | PDF | 0.15 | 5 pages (5 text, 0 low-text) | LOW |

## Representative Samples for Core Integration & Demo
1. `Reports/NH 753B Draft DPR (Main Report)-R1.pdf` (Main DPR text & project facts)
2. `Technical Schedules (PDF Files)/Schedule A (NH-753B).pdf` & `Schedule B (NH-753B).pdf` (Chainages, carriageway, technical schedules)
3. `PATSC Documents/Cost Estimate - Road works (R4) (15.09.2026).xlsx` (BOQ / Cost Estimate)
4. `Typical Cross Sections/NH 753B TCS -02-09-2026.pdf` (Compact drawing PDF for Phase 4/Drawing Analysis)

## Technical Risks Identified
- Excel workbooks may contain >1M trailing empty rows (`HCR` sheet); extractor must drop completely empty rows/columns and cap blank streaks.
- Drawing PDFs >200 MB exceed Streamlit's default upload limit and can exhaust 8 GB RAM if processed with `pdfplumber` on every page.
