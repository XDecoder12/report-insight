
import unittest

from core.schemas import (
    DocumentData,
    ExtractedFact,
    SourceReference,
)

from rules.chainage_rules import validate_chainage

from core.validation import validate_documents


def create_chainage_document(
    start="10+000",
    end="20+000",
    length=10,
    continuous=True
):

    document = DocumentData(
        document_name="Synthetic_Schedule.pdf",
        document_type="TECHNICAL_SCHEDULE"
    )

    for field_name, value, unit in [

        ("start_chainage", start, None),
        ("end_chainage", end, None),
        ("project_length", length, "km")

    ]:

        document.facts.append(
            ExtractedFact(
                field_name=field_name,
                value=value,
                category="GEOMETRY",
                unit=unit,
                source=SourceReference(
                    document_name=document.document_name,
                    page_number=5
                ),
                metadata={
                    "section_id": "PROJECT",
                    "continuous_chainage": continuous,
                    "chainage_direction": "increasing"
                }
            )
        )

    return document


class TestChainageRules(unittest.TestCase):

    def test_correct_chainage(self):

        document = create_chainage_document()

        self.assertEqual(
            validate_chainage([document]), []
        )

    def test_length_mismatch(self):

        document = create_chainage_document(
            length=10.5
        )

        observations = validate_chainage(
            [document]
        )

        self.assertEqual(len(observations), 1)

        self.assertEqual(
            observations[0].rule_id,
            "VAL-012"
        )

        self.assertEqual(
            observations[0].difference,
            500
        )

    def test_invalid_sequence(self):

        document = create_chainage_document(
            start="20+000",
            end="10+000"
        )

        observations = validate_chainage(
            [document]
        )

        self.assertEqual(
            observations[0].rule_id,
            "VAL-011"
        )

    def test_invalid_format(self):

        document = create_chainage_document(
            start="Invalid"
        )

        observations = validate_chainage(
            [document]
        )

        self.assertEqual(
            observations[0].rule_id,
            "VAL-010"
        )

    def test_missing_end_chainage(self):

        document = create_chainage_document(
            end=None
        )

        observations = validate_chainage(
            [document]
        )

        self.assertEqual(
            observations[0].rule_id,
            "VAL-013"
        )

    def test_missing_length(self):

        document = create_chainage_document(
            length=None
        )

        observations = validate_chainage(
            [document]
        )

        self.assertEqual(
            observations[0].rule_id,
            "VAL-013"
        )

    def test_unconfirmed_continuity(self):

        document = create_chainage_document(
            continuous=False
        )

        observations = validate_chainage(
            [document]
        )

        self.assertEqual(
            observations[0].rule_id,
            "VAL-013"
        )

    def test_tolerance(self):

        document = create_chainage_document(
            length=10.0005
        )

        self.assertEqual(
            validate_chainage([document]), []
        )

    def test_evidence_count(self):

        document = create_chainage_document(
            length=10.5
        )

        observations = validate_chainage(
            [document]
        )

        self.assertEqual(
            len(observations[0].evidence), 3
        )

    def test_empty_documents(self):

        self.assertEqual(
            validate_chainage([]), []
        )

    def test_engine_integration(self):

        document = create_chainage_document(
            length=10.5
        )

        observations = validate_documents(
            [document]
        )

        self.assertTrue(
            any(
                obs.rule_id == "VAL-012"
                for obs in observations
            )
        )


if __name__ == "__main__":
    unittest.main()
