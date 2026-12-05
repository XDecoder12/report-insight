
import unittest
import json

from core.schemas import (
    SourceReference,
    ExtractedFact,
    BOQItem,
    Observation,
    DocumentData,
)


class TestSchema(unittest.TestCase):

    def setUp(self):
        self.source = SourceReference(
            document_name="Sample_DPR.pdf",
            page_number=12,
            table_reference="Table 3"
        )

    def test_extracted_fact(self):
        fact = ExtractedFact(
            field_name="project_length",
            value=45.6,
            unit="km",
            category="TECHNICAL",
            source=self.source
        )

        self.assertEqual(fact.value, 45.6)
        self.assertEqual(fact.unit, "km")
        self.assertEqual(
            fact.source.page_number, 12
        )

    def test_boq_item(self):
        item = BOQItem(
            item_code="BOQ-001",
            description="Earthwork excavation",
            unit="m3",
            quantity=100,
            rate=500,
            amount=55000,
            source=self.source
        )

        self.assertEqual(
            item.quantity * item.rate, 50000
        )

    def test_observation(self):
        observation = Observation(
            rule_id="VAL-004",
            category="BOQ",
            severity="HIGH",
            title="Arithmetic mismatch",
            description="Quantity x rate mismatch",
            expected_value=50000,
            actual_value=55000,
            difference=5000,
            evidence=[self.source]
        )

        self.assertEqual(
            observation.review_status, "PENDING"
        )

        self.assertEqual(
            len(observation.evidence), 1
        )

    def test_document_serialization(self):
        document = DocumentData(
            document_name="Sample_DPR.pdf",
            document_type="DPR"
        )

        document.facts.append(
            ExtractedFact(
                field_name="project_length",
                value=45.6,
                category="TECHNICAL",
                unit="km",
                source=self.source
            )
        )

        result = document.to_dict()

        self.assertEqual(
            result["facts"][0]["value"], 45.6
        )

        self.assertEqual(
            result["schema_version"], "1.0"
        )

        json.dumps(result)


if __name__ == "__main__":
    unittest.main()
