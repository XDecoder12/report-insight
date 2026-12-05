
import unittest

from collections import Counter

from mock_data import create_mock_documents

from core.validation import validate_documents

from rules.rule_registry import get_all_rules


class TestValidationEngine(unittest.TestCase):

    def setUp(self):

        self.documents = create_mock_documents()

        self.observations = validate_documents(
            self.documents
        )

        self.rule_counts = Counter(
            observation.rule_id
            for observation in self.observations
        )

    def test_rule_registry(self):

        self.assertEqual(
            len(get_all_rules()), 13
        )

    def test_missing_project_information(self):

        self.assertEqual(
            self.rule_counts["VAL-001"], 1
        )

    def test_missing_boq_values(self):

        self.assertEqual(
            self.rule_counts["VAL-002"], 1
        )

    def test_duplicate_detection(self):

        self.assertEqual(
            self.rule_counts["VAL-003"], 1
        )

    def test_boq_arithmetic(self):

        self.assertEqual(
            self.rule_counts["VAL-004"], 1
        )

        observation = next(
            obs for obs in self.observations
            if obs.rule_id == "VAL-004"
        )

        self.assertEqual(
            observation.expected_value, 150000
        )

        self.assertEqual(
            observation.actual_value, 160000
        )

        self.assertEqual(
            observation.difference, 10000
        )

    def test_missing_boq_unit(self):

        self.assertEqual(
            self.rule_counts["VAL-005"], 1
        )

    def test_project_length_mismatch(self):

        self.assertEqual(
            self.rule_counts["VAL-006"], 1
        )

    def test_technical_parameter_mismatch(self):

        self.assertEqual(
            self.rule_counts["VAL-007"], 1
        )

    def test_total_observations(self):

        self.assertEqual(
            len(self.observations), 8
        )

    def test_evidence_availability(self):

        for observation in self.observations:

            self.assertGreater(
                len(observation.evidence), 0
            )

    def test_cross_document_evidence(self):

        for observation in self.observations:

            if observation.rule_id in [
                "VAL-006", "VAL-007"
            ]:

                self.assertEqual(
                    len(observation.evidence), 2
                )

    def test_empty_documents(self):

        self.assertEqual(
            validate_documents([]), []
        )
        
    
    def test_equivalent_cross_document_units(self):

        documents = create_mock_documents()

        for fact in documents[1].facts:

            if fact.field_name == "project_length":
                fact.value = 45600
                fact.unit = "m"

        observations = validate_documents(documents)

        length_observations = [
            obs for obs in observations
            if obs.rule_id == "VAL-006"
        ]

        self.assertEqual(
            len(length_observations), 0
        )

    def test_different_cross_document_units(self):

        documents = create_mock_documents()

        for fact in documents[1].facts:

            if fact.field_name == "project_length":
                fact.value = 46200
                fact.unit = "m"

        observations = validate_documents(documents)

        length_observations = [
            obs for obs in observations
            if obs.rule_id == "VAL-006"
        ]

        self.assertEqual(
            len(length_observations), 1
        )

        self.assertEqual(
            length_observations[0].difference,
            600.0
        )

    def test_incompatible_cross_document_units(self):

        documents = create_mock_documents()

        for fact in documents[1].facts:

            if fact.field_name == "project_length":
                fact.value = 45600
                fact.unit = "kg"

        observations = validate_documents(documents)

        length_observations = [
            obs for obs in observations
            if obs.rule_id == "VAL-006"
        ]

        self.assertEqual(
            len(length_observations), 0
        )

if __name__ == "__main__":
    unittest.main()
