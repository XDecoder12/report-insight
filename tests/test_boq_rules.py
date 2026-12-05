
import unittest

from mock_data import create_mock_documents

from rules.boq_rules import validate_boq_totals


class TestBOQTotals(unittest.TestCase):

    def setUp(self):

        self.documents = create_mock_documents()

        self.boq = self.documents[2]

    def test_incorrect_boq_total(self):

        observations = validate_boq_totals(
            self.documents
        )

        self.assertEqual(len(observations), 1)

        observation = observations[0]

        self.assertEqual(
            observation.rule_id, "VAL-008"
        )

        self.assertEqual(
            observation.expected_value, 375000
        )

        self.assertEqual(
            observation.actual_value, 390000
        )

        self.assertEqual(
            observation.difference, 15000
        )

    def test_correct_boq_total(self):

        self.boq.facts[0].value = 375000

        observations = validate_boq_totals(
            self.documents
        )

        self.assertEqual(len(observations), 0)

    def test_missing_boq_total(self):

        self.boq.facts.clear()

        observations = validate_boq_totals(
            self.documents
        )

        self.assertEqual(len(observations), 1)

        self.assertEqual(
            observations[0].rule_id,
            "VAL-009"
        )

    def test_missing_line_amount(self):

        self.boq.boq_items[0].amount = None

        observations = validate_boq_totals(
            self.documents
        )

        self.assertEqual(len(observations), 1)

        self.assertEqual(
            observations[0].rule_id,
            "VAL-009"
        )

    def test_total_in_lakhs(self):

        self.boq.facts[0].value = 3.75
        self.boq.facts[0].unit = "lakh"

        observations = validate_boq_totals(
            self.documents
        )

        self.assertEqual(len(observations), 0)

    def test_total_in_crores(self):

        self.boq.facts[0].value = 0.0375
        self.boq.facts[0].unit = "crore"

        observations = validate_boq_totals(
            self.documents
        )

        self.assertEqual(len(observations), 0)

    def test_evidence_references(self):

        observations = validate_boq_totals(
            self.documents
        )

        self.assertEqual(
            len(observations[0].evidence), 7
        )

    def test_unconfirmed_scope(self):

        self.boq.facts[0].metadata[
            "scope_complete"
        ] = False

        observations = validate_boq_totals(
            self.documents
        )

        self.assertEqual(len(observations), 1)

        self.assertEqual(
            observations[0].rule_id,
            "VAL-009"
        )

    def test_invalid_total(self):

        self.boq.facts[0].value = "N/A"

        observations = validate_boq_totals(
            self.documents
        )

        self.assertEqual(len(observations), 1)

        self.assertEqual(
            observations[0].rule_id,
            "VAL-009"
        )

    def test_empty_input(self):

        self.assertEqual(
            validate_boq_totals([]),
            []
        )


if __name__ == "__main__":
    unittest.main()
