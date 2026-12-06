import json
import unittest
from io import BytesIO

import openpyxl
import pymupdf

from core.extraction import extract_document
from core.normalization import normalize_documents
from core.schemas import DocumentData
from core.validation import validate_documents


def _make_dpr_pdf_bytes() -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text(
        (72, 72),
        (
            "Project Name: Rehabilitation and Upgradation of NH-753B\n"
            "Project Length: 42.50 km\n"
            "Completion Period: 24 months\n"
            "Number of Lanes: 2\n"
            "Carriageway Width: 10.0 m\n"
            "Design Speed: 100 km/h\n"
            "Start Chainage: Km 100+000\n"
            "End Chainage: Km 142+500\n"
        ),
    )
    data = doc.tobytes()
    doc.close()
    return data


def _make_boq_xlsx_bytes() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Road_BOQ"
    ws.append(["Bill of Quantities"])
    ws.append(["Item No", "Description", "Unit", "Quantity", "Rate", "Amount"])
    ws.append(["1.01", "Subgrade preparation", "cum", 100.0, 500.0, 50000.0])
    ws.append(["1.02", "Granular sub-base", None, None, 1200.0, 24000.0])
    ws.append(["", "Sub-Total", "", None, None, 50000.0])
    ws.append(["", "Grand Total", "", None, None, 74000.0])

    buf = BytesIO()
    wb.save(buf)
    wb.close()
    return buf.getvalue()


class TestNormalization(unittest.TestCase):
    def test_normalize_dpr_facts_and_sources(self):
        doc = extract_document(_make_dpr_pdf_bytes(), "Main_DPR.pdf", document_type="DPR")
        normalize_documents([doc])

        facts_by_name = {f.field_name: f for f in doc.facts}
        self.assertIn("project_name", facts_by_name)
        self.assertEqual(facts_by_name["project_length"].value, 42.5)
        self.assertEqual(facts_by_name["project_length"].unit, "km")
        self.assertEqual(facts_by_name["completion_period"].value, 24.0)
        self.assertEqual(facts_by_name["number_of_lanes"].value, 2.0)
        self.assertEqual(facts_by_name["carriageway_width"].value, 10.0)
        self.assertEqual(facts_by_name["design_speed"].value, 100.0)
        self.assertEqual(facts_by_name["project_length"].source.page_number, 1)
        self.assertIsNotNone(facts_by_name["project_length"].source.excerpt)

    def test_normalize_excel_boq_and_exclude_totals(self):
        doc = extract_document(_make_boq_xlsx_bytes(), "Estimate.xlsx", document_type="BOQ")
        normalize_documents([doc])

        self.assertEqual(len(doc.boq_items), 2)
        self.assertEqual(doc.boq_items[0].item_code, "1.01")
        self.assertEqual(doc.boq_items[0].source.sheet_name, "Road_BOQ")
        self.assertEqual(doc.boq_items[0].source.row_number, 3)
        self.assertIsNone(doc.boq_items[1].quantity)
        self.assertIsNone(doc.boq_items[1].unit)

        total_facts = [f for f in doc.facts if f.field_name == "boq_total"]
        self.assertEqual(len(total_facts), 1)
        self.assertEqual(total_facts[0].value, 74000.0)

    def test_normalize_pdf_table_with_offset_header(self):
        doc = DocumentData(
            document_name="Table_DPR.pdf",
            document_type="DPR",
            text_chunks=[
                {
                    "chunk_id": "T1",
                    "document_name": "Table_DPR.pdf",
                    "page_number": 4,
                    "table_reference": "Page 4, Table 1",
                    "source_type": "PDF_TABLE",
                    "content": [
                        ["Roadway Items"],
                        ["Sr No", "Description", "Unit", "Qty", "Rate", "Amount"],
                        ["2.01", "Bituminous Macadam", "cum", "10", "5,000", "50,000"],
                        ["", "Total", "", "", "", "50,000"],
                    ],
                }
            ],
        )
        normalize_documents([doc])
        self.assertEqual(len(doc.boq_items), 1)
        self.assertEqual(doc.boq_items[0].amount, 50000.0)
        self.assertEqual(doc.boq_items[0].source.page_number, 4)
        self.assertEqual(doc.boq_items[0].source.table_reference, "Page 4, Table 1")

    def test_integration_with_validate_documents(self):
        dpr_doc = extract_document(_make_dpr_pdf_bytes(), "Main_DPR.pdf", document_type="DPR")
        boq_doc = extract_document(_make_boq_xlsx_bytes(), "Estimate.xlsx", document_type="BOQ")
        normalize_documents([dpr_doc, boq_doc])

        observations = validate_documents([dpr_doc, boq_doc])
        rule_ids = {obs.rule_id for obs in observations}

        self.assertNotIn("VAL-001", rule_ids)
        self.assertIn("VAL-002", rule_ids)
        self.assertIn("VAL-005", rule_ids)
        json.dumps([o.to_dict() for o in observations])


if __name__ == "__main__":
    unittest.main()
