import json
import unittest
from io import BytesIO

import openpyxl
import pymupdf

from core.extraction import extract_document


def _make_pdf_bytes(pages: list[str]) -> bytes:
    doc = pymupdf.open()
    for text in pages:
        page = doc.new_page()
        if text:
            page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def _make_xlsx_bytes() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "BOQ_Main"
    ws.append(["NH-753B Road Works Estimate"])
    ws.append(["Item No", "Description", "Unit", "Quantity", "Rate", "Amount"])
    ws.append(["1.01", "Clearing and grubbing road land", "ha", 12.5, 50000, 625000])
    ws.append(["1.02", "Excavation in ordinary soil", "cum", None, 250, None])
    ws.append(["", "Grand Total", "", None, None, 625000])

    buf = BytesIO()
    wb.save(buf)
    wb.close()
    return buf.getvalue()


class TestExtraction(unittest.TestCase):
    def test_extract_text_pdf(self):
        pdf_bytes = _make_pdf_bytes([
            "Project Name: Four Laning of NH-753B\nProject Length: 42.5 km\nDesign Speed: 100 km/h",
            "Short",
        ])
        doc = extract_document(pdf_bytes, "Sample_DPR.pdf", document_type="DPR")

        self.assertEqual(doc.document_name, "Sample_DPR.pdf")
        self.assertEqual(doc.document_type, "DPR")

        text_chunks = [c for c in doc.text_chunks if c.get("source_type") == "PDF_TEXT"]
        self.assertEqual(len(text_chunks), 2)
        self.assertEqual(text_chunks[0]["page_number"], 1)
        self.assertEqual(text_chunks[1]["page_number"], 2)
        self.assertIn("chunk_id", text_chunks[0])
        self.assertIn("text", text_chunks[0])
        self.assertTrue(any("Page 2" in w for w in doc.extraction_warnings))
        json.dumps(doc.to_dict())

    def test_extract_excel_workbook(self):
        xlsx_bytes = _make_xlsx_bytes()
        doc = extract_document(xlsx_bytes, "Sample_BOQ.xlsx", document_type="BOQ")

        self.assertEqual(doc.document_name, "Sample_BOQ.xlsx")
        self.assertEqual(doc.document_type, "BOQ")
        self.assertEqual(len(doc.text_chunks), 1)

        sheet_chunk = doc.text_chunks[0]
        self.assertEqual(sheet_chunk["sheet_name"], "BOQ_Main")
        self.assertIsNone(sheet_chunk["page_number"])
        self.assertEqual(sheet_chunk["content"][0]["row_number"], 1)
        self.assertEqual(sheet_chunk["content"][2]["row_number"], 3)
        json.dumps(doc.to_dict())

    def test_drawing_skips_pdf_tables(self):
        pdf_bytes = _make_pdf_bytes(["Cross Section Chainage 10+000 to 12+000"])
        doc = extract_document(pdf_bytes, "TCS_Drawing.pdf", document_type="DRAWING")
        table_chunks = [c for c in doc.text_chunks if c.get("source_type") == "PDF_TABLE"]
        self.assertEqual(len(table_chunks), 0)
        self.assertTrue(any("DRAWING" in w for w in doc.extraction_warnings))

    def test_invalid_and_unsupported_files(self):
        with self.assertRaises(ValueError):
            extract_document(b"not-a-pdf", "broken.pdf", document_type="DPR")

        with self.assertRaises(ValueError):
            extract_document(b"hello", "notes.txt", document_type="OTHER")


if __name__ == "__main__":
    unittest.main()
