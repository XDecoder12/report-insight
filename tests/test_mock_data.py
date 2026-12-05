
import unittest
import json

from mock_data import create_mock_documents


class TestMockData(unittest.TestCase):

    def setUp(self):
        self.documents = create_mock_documents()

    def test_document_count(self):
        self.assertEqual(len(self.documents), 3)

    def test_fact_count(self):
        total_facts = sum(
            len(doc.facts)
            for doc in self.documents
        )

        self.assertEqual(total_facts, 10)

    def test_boq_count(self):
        total_items = sum(
            len(doc.boq_items)
            for doc in self.documents
        )

        self.assertEqual(total_items, 6)

    def test_source_references(self):

        for document in self.documents:

            for fact in document.facts:
                self.assertEqual(
                    fact.source.document_name,
                    document.document_name
                )

            for item in document.boq_items:
                self.assertEqual(
                    item.source.document_name,
                    document.document_name
                )

    def test_serialization(self):

        data = [
            document.to_dict()
            for document in self.documents
        ]

        result = json.dumps(data)

        self.assertIsInstance(result, str)


if __name__ == "__main__":
    unittest.main()
