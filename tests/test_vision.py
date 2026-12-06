import unittest
from io import BytesIO

import pymupdf
from PIL import Image, ImageDraw

from core.extraction import extract_document, is_ocr_available
from core.reporting import generate_pdf_report, observations_to_csv_bytes
from core.schemas import Observation, SourceReference
from core.vision import build_drawing_document


def _make_drawing_pdf_bytes() -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text(
        (72, 72),
        (
            "TYPICAL CROSS SECTION (TCS)\n"
            "2-Lane Highway with Paved Shoulder\n"
            "Carriageway Width: 7.0 m\n"
            "Paved Shoulder Width: 1.5 m\n"
            "Design Speed: 100 km/h\n"
            "Scale 1:100\n"
            "Chainage Km 10+000 to Km 25+500\n"
        ),
    )
    data = doc.tobytes()
    doc.close()
    return data


def _make_scanned_pdf_bytes() -> bytes:
    img = Image.new("RGB", (800, 200), "white")
    draw = ImageDraw.Draw(img)
    draw.text((30, 60), "Project Length: 42.5 km\nDesign Speed: 100 km/h", fill="black")
    buf = BytesIO()
    img.save(buf, format="PNG")

    pdf = pymupdf.open()
    page = pdf.new_page(width=800, height=200)
    page.insert_image(pymupdf.Rect(0, 0, 800, 200), stream=buf.getvalue())
    data = pdf.tobytes()
    pdf.close()
    return data


class TestVisionAndOCR(unittest.TestCase):
    def test_build_drawing_document_extracts_parameters(self):
        doc, pages = build_drawing_document(
            _make_drawing_pdf_bytes(), "TCS_Sample.pdf", enable_ocr=False
        )
        self.assertEqual(doc.document_type, "DRAWING")
        self.assertEqual(len(pages), 1)
        fields = {f.field_name: f.value for f in doc.facts}
        self.assertEqual(fields.get("carriageway_width"), 7.0)
        self.assertEqual(fields.get("shoulder_width"), 1.5)
        self.assertEqual(fields.get("design_speed"), 100.0)
        self.assertEqual(fields.get("number_of_lanes"), 2.0)

    def test_selective_ocr_on_scanned_pdf(self):
        scan_bytes = _make_scanned_pdf_bytes()
        doc_no_ocr = extract_document(scan_bytes, "Scan.pdf", document_type="DPR", enable_ocr=False)
        self.assertFalse(doc_no_ocr.text_chunks[0].get("ocr_used"))

        if is_ocr_available():
            doc_ocr = extract_document(scan_bytes, "Scan.pdf", document_type="DPR", enable_ocr=True)
            self.assertTrue(doc_ocr.text_chunks[0].get("ocr_used"))
            self.assertTrue(len(doc_ocr.text_chunks[0].get("text", "")) > 0)

    def test_reporting_csv_and_pdf(self):
        doc, _ = build_drawing_document(_make_drawing_pdf_bytes(), "TCS_Sample.pdf", enable_ocr=False)
        obs = [
            Observation(
                rule_id="VAL-007",
                category="TECHNICAL",
                severity="MEDIUM",
                title="Technical parameter mismatch",
                description="Carriageway width mismatch test",
                evidence=[SourceReference(document_name="TCS_Sample.pdf", page_number=1)],
            )
        ]
        csv_bytes = observations_to_csv_bytes(obs)
        pdf_bytes = generate_pdf_report([doc], obs)
        self.assertIn(b"VAL-007", csv_bytes)
        self.assertTrue(pdf_bytes.startswith(b"%PDF-"))


if __name__ == "__main__":
    unittest.main()
