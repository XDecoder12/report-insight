
"""
Final regression tests for DPR Insight AI.

Tests false positives, edge cases, evidence
availability and output serialization.
"""

import unittest
import json

from core.schemas import (
    DocumentData,
    ExtractedFact,
    BOQItem,
    SourceReference,
)

from core.validation import validate_documents

from mock_data import create_mock_documents


def create_clean_boq():

    document = DocumentData(
        document_name="Clean_BOQ.xlsx",
        document_type="BOQ"
    )

    document.boq_items.append(
        BOQItem(
            item_code="BOQ-001",
            description="Earthwork",
            unit="m3",
            quantity=100,
            rate=500,
            amount=50000,
            source=SourceReference(
                document_name=document.document_name,
                sheet_name="BOQ",
                row_number=2
            )
        )
    )

    document.facts.append(
        ExtractedFact(
            field_name="boq_total",
            value=50000,
            unit="INR",
            category="FINANCIAL",
            source=SourceReference(
                document_name=document.document_name,
                sheet_name="BOQ",
                row_number=3
            ),
            metadata={
                "section_id": "",
                "scope_complete": True
            }
        )
    )

    return document


class TestRegression(unittest.TestCase):

    def test_clean_boq_no_false_positives(self):

        document = create_clean_boq()

        observations = validate_documents(
            [document]
        )

        self.assertEqual(observations, [])


    def test_zero_quantity_is_valid(self):

        document = create_clean_boq()

        document.boq_items[0].quantity = 0
        document.boq_items[0].amount = 0
        document.facts[0].value = 0

        observations = validate_documents(
            [document]
        )

        self.assertEqual(observations, [])


    def test_invalid_numeric_input(self):

        document = create_clean_boq()

        document.boq_items[0].quantity = "Invalid"

        observations = validate_documents(
            [document]
        )

        rule_ids = [
            obs.rule_id for obs in observations
        ]

        self.assertIn("VAL-002", rule_ids)

        self.assertNotIn("VAL-004", rule_ids)


    def test_boq_rounding_tolerance(self):

        document = create_clean_boq()

        document.boq_items[0].amount = 50000.005

        document.facts[0].value = 50000.005

        observations = validate_documents(
            [document]
        )

        self.assertEqual(observations, [])


    def test_different_project_sections(self):

        documents = create_mock_documents()

        for fact in documents[0].facts:

            if fact.field_name == "project_length":

                fact.metadata["section_id"] = "SECTION-A"

        for fact in documents[1].facts:

            if fact.field_name == "project_length":

                fact.metadata["section_id"] = "SECTION-B"

        observations = validate_documents(
            documents
        )

        self.assertFalse(
            any(
                obs.rule_id == "VAL-006"
                for obs in observations
            )
        )


    def test_observation_json_serialization(self):

        observations = validate_documents(
            create_mock_documents()
        )

        serialized = json.dumps(
            [
                observation.to_dict()
                for observation in observations
            ],
            allow_nan=False
        )

        self.assertIsInstance(serialized, str)


    def test_all_observations_have_evidence(self):

        observations = validate_documents(
            create_mock_documents()
        )

        for observation in observations:

            self.assertTrue(
                observation.evidence
            )

            for source in observation.evidence:

                self.assertTrue(
                    source.document_name
                )


    def test_unique_observation_ids(self):

        observations = validate_documents(
            create_mock_documents()
        )

        ids = [
            obs.observation_id
            for obs in observations
        ]

        self.assertEqual(
            len(ids),
            len(set(ids))
        )


if __name__ == "__main__":
    unittest.main()
