
import unittest

from core.rag import split_text, build_chunks
from core.schemas import DocumentData


class TestTextChunking(unittest.TestCase):

    def test_empty_text(self):
        self.assertEqual(split_text(""), [])

    def test_whitespace_text(self):
        self.assertEqual(split_text("   "), [])

    def test_short_text(self):
        text = "Highway design speed is 80 kmph"

        self.assertEqual(
            split_text(text, 10, 2),
            [text],
        )

    def test_long_text(self):
        text = " ".join(
            f"word{i}" for i in range(25)
        )

        chunks = split_text(text, 10, 2)

        self.assertEqual(len(chunks), 3)

        for chunk in chunks:
            self.assertLessEqual(
                len(chunk.split()), 10
            )

    def test_overlap(self):
        text = "one two three four five six seven eight"

        chunks = split_text(text, 5, 2)

        self.assertEqual(
            chunks[0].split()[-2:],
            chunks[1].split()[:2],
        )

    def test_invalid_chunk_size(self):
        with self.assertRaises(ValueError):
            split_text("sample", 0, 0)

    def test_invalid_overlap(self):
        with self.assertRaises(ValueError):
            split_text("sample", 5, 5)

    def test_negative_overlap(self):
        with self.assertRaises(ValueError):
            split_text("sample", 5, -1)


class TestDocumentChunking(unittest.TestCase):

    def test_empty_documents(self):
        self.assertEqual(build_chunks([]), [])

    def test_pdf_source_metadata(self):
        document = DocumentData(
            document_name="DPR.pdf",
            document_type="DPR",
        )

        document.text_chunks.append({
            "chunk_id": "DPR-P001",
            "page_number": 1,
            "source_type": "PDF_TEXT",
            "text": "The design speed is 80 kmph.",
        })

        chunks = build_chunks([document])

        self.assertEqual(len(chunks), 1)
        self.assertEqual(
            chunks[0].document_name, "DPR.pdf"
        )
        self.assertEqual(chunks[0].page_number, 1)
        self.assertEqual(
            chunks[0].parent_chunk_id, "DPR-P001"
        )

    def test_excel_row_metadata(self):
        document = DocumentData(
            document_name="BOQ.xlsx",
            document_type="BOQ",
        )

        document.text_chunks.append({
            "chunk_id": "BOQ-S01",
            "sheet_name": "Estimate",
            "source_type": "EXCEL_SHEET",
            "content": [
                {
                    "row_number": 10,
                    "values": ["Earthwork", 100, 250],
                },
                {
                    "row_number": 15,
                    "values": ["Concrete", 50, 500],
                },
            ],
        })

        chunks = build_chunks([document])

        self.assertEqual(len(chunks), 2)
        self.assertEqual(
            chunks[0].sheet_name, "Estimate"
        )
        self.assertEqual(chunks[0].row_number, 10)
        self.assertEqual(chunks[1].row_number, 15)

    def test_all_excel_rows_processed(self):
        document = DocumentData(
            document_name="Large_BOQ.xlsx",
            document_type="BOQ",
        )

        rows = [
            {
                "row_number": i,
                "values": [f"Item {i}", 100, 250],
            }
            for i in range(1, 251)
        ]

        document.text_chunks.append({
            "chunk_id": "BOQ-S01",
            "sheet_name": "BOQ",
            "source_type": "EXCEL_SHEET",
            "content": rows,
            "text": "Limited preview",
        })

        chunks = build_chunks([document])

        self.assertEqual(len(chunks), 250)
        self.assertEqual(chunks[-1].row_number, 250)

    def test_table_reference(self):
        document = DocumentData(
            document_name="Schedule.pdf",
            document_type="TECHNICAL_SCHEDULE",
        )

        document.text_chunks.append({
            "source_type": "PDF_TABLE",
            "page_number": 5,
            "table_reference": "Page 5, Table 2",
            "text": "Design speed | 80 kmph",
        })

        chunks = build_chunks([document])

        self.assertEqual(
            chunks[0].table_reference,
            "Page 5, Table 2",
        )

    def test_multiple_documents(self):
        documents = []

        for filename in ["DPR.pdf", "Schedule.pdf"]:
            document = DocumentData(
                document_name=filename,
                document_type="DPR",
            )

            document.text_chunks.append({
                "text": "Highway technical information",
                "page_number": 1,
            })

            documents.append(document)

        chunks = build_chunks(documents)

        self.assertEqual(len(chunks), 2)
        self.assertNotEqual(
            chunks[0].chunk_id,
            chunks[1].chunk_id,
        )

    def test_unique_chunk_ids(self):
        document = DocumentData(
            document_name="DPR.pdf",
            document_type="DPR",
        )

        document.text_chunks.append({
            "text": " ".join(
                f"word{i}" for i in range(100)
            ),
            "page_number": 1,
        })

        chunks = build_chunks(
            [document],
            chunk_size=10,
            overlap=2,
        )

        ids = [chunk.chunk_id for chunk in chunks]

        self.assertEqual(len(ids), len(set(ids)))

    def test_chunk_serialization(self):
        document = DocumentData(
            document_name="DPR.pdf",
            document_type="DPR",
        )

        document.text_chunks.append({
            "text": "Sample highway content",
            "page_number": 3,
        })

        chunk = build_chunks([document])[0]
        data = chunk.to_dict()

        self.assertIsInstance(data, dict)
        self.assertEqual(data["page_number"], 3)

    def test_empty_source_content(self):
        document = DocumentData(
            document_name="Empty.pdf",
            document_type="DPR",
        )

        document.text_chunks.append({
            "text": " ",
            "page_number": 1,
        })

        self.assertEqual(
            build_chunks([document]), []
        )


if __name__ == "__main__":
    unittest.main()
