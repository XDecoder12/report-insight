# DPR Insight AI

### Extract. Verify. Validate.

**Intelligent Highway DPR Validation & Compliance System**

DPR Insight AI is an AI-assisted system designed to help review Detailed Project Reports (DPRs) for highway infrastructure projects.

The system aims to extract information from technical documents, identify inconsistencies across documents, perform rule-based validations, and generate evidence-linked observations for human review.

## Problem Statement

Highway DPRs contain large volumes of technical information spread across reports, schedules, drawings, tables, and Bills of Quantities (BOQs).

Manually reviewing these documents can be time-consuming and may make it difficult to identify missing information, numerical discrepancies, and inconsistencies.

DPR Insight AI aims to make this review process more structured, traceable, and efficient.

## Planned Features

- Multi-document PDF and Excel uploads
- PDF text and table extraction
- Structured technical information extraction
- Technical schedule validation
- Cross-document consistency checks
- Missing information and completeness checks
- BOQ arithmetic and duplicate checks
- Curated IRC/MoRTH compliance checks
- Drawing analysis using OCR and computer vision
- Evidence-linked observations with page references
- Severity classification and human review
- Downloadable observation reports
- Local RAG-based document assistant

## Technology Stack

| Component | Planned Technology |
|---|---|
| Programming Language | Python |
| User Interface | Streamlit |
| PDF Processing | PyMuPDF, pdfplumber |
| Data Processing | Pandas, OpenPyXL |
| Computer Vision | OpenCV |
| OCR | Tesseract |
| Vector Search | FAISS |
| Local Embeddings | Sentence Transformers |
| Reporting | Pandas, ReportLab |

Technology choices may be adjusted during development.

## Project Structure

The application will be organized into separate modules for document extraction, validation, drawing analysis, retrieval, reporting, and the user interface.

## Project Status

**Development in progress.**

This repository currently contains the project foundation. Features will be implemented and tested incrementally.

## Running the Project

### 1. Create a virtual environment

python -m venv .venv

### 2. Activate the environment

Windows:
.venv\Scripts\Activate.ps1

macOS/Linux:
source .venv/bin/activate

### 3. Install dependencies

pip install -r requirements.txt

### 4. Start the application

streamlit run app.py

## Sample Document Inventory

Run the local inspection script:

python scripts/inspect_samples.py "PATH_TO_SAMPLE_FOLDER"

## Important Note

Sample DPR documents and other potentially confidential project data must not be committed to this repository.

The project should use authorized sample documents and follow applicable data confidentiality requirements.

## Team

Developed by a two-member team for NHAI Innovation Hackathon 8.0.