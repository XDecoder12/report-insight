
"""
Chainage validation rules for DPR Insight AI.
"""

from decimal import Decimal

from core.schemas import Observation

from core.numeric_utils import is_missing

from core.chainage_utils import parse_chainage

from core.unit_utils import convert_value

from rules.rule_registry import get_rule


CHAINAGE_TOLERANCE = Decimal("1")


def make_observation(
    rule_id,
    description,
    evidence,
    expected_value=None,
    actual_value=None,
    difference=None
):

    rule = get_rule(rule_id)

    return Observation(
        rule_id=rule_id,
        category=rule["category"],
        severity=rule["severity"],
        title=rule["title"],
        description=description,
        evidence=evidence,
        expected_value=expected_value,
        actual_value=actual_value,
        difference=difference
    )


def validate_chainage(documents):

    observations = []

    relevant_fields = {
        "start_chainage",
        "end_chainage",
        "project_length",
        "section_length"
    }

    for document in documents:

        sections = {}

        # Group facts according to project section.
        for fact in document.facts:

            if fact.field_name not in relevant_fields:
                continue

            section_id = str(
                fact.metadata.get("section_id", "")
            )

            sections.setdefault(
                section_id, {}
            ).setdefault(
                fact.field_name, []
            ).append(fact)

        for section_id, facts in sections.items():

            start_facts = facts.get(
                "start_chainage", []
            )

            end_facts = facts.get(
                "end_chainage", []
            )

            # Ignore sections without chainage data.
            if not start_facts and not end_facts:
                continue

            evidence = [
                fact.source
                for fact in start_facts + end_facts
            ]

            # Do not arbitrarily select between
            # multiple chainage records.
            if (
                len(start_facts) != 1
                or len(end_facts) != 1
            ):

                observations.append(
                    make_observation(
                        rule_id="VAL-013",
                        description=(
                            f"Section '{section_id}' has "
                            "missing or ambiguous start "
                            "or end chainage information."
                        ),
                        evidence=evidence
                    )
                )

                continue

            start_fact = start_facts[0]
            end_fact = end_facts[0]

            parsed = {}

            # Validate chainage format.
            for fact in [start_fact, end_fact]:

                value = parse_chainage(
                    fact.value,
                    fact.unit
                )

                if value is None:

                    rule_id = (
                        "VAL-013"
                        if is_missing(fact.value)
                        else "VAL-010"
                    )

                    observations.append(
                        make_observation(
                            rule_id=rule_id,
                            description=(
                                f"Unable to interpret "
                                f"{fact.field_name}: "
                                f"{fact.value!r}. "
                                "Manual review required."
                            ),
                            evidence=[fact.source],
                            actual_value=fact.value
                        )
                    )

                else:

                    parsed[fact.field_name] = value

            if len(parsed) != 2:
                continue

            # Confirm that a simple chainage
            # subtraction is applicable.
            if not all(
                fact.metadata.get(
                    "continuous_chainage"
                ) is True
                and fact.metadata.get(
                    "chainage_direction"
                ) == "increasing"
                for fact in [start_fact, end_fact]
            ):

                observations.append(
                    make_observation(
                        rule_id="VAL-013",
                        description=(
                            "Continuous, increasing "
                            "chainage has not been "
                            "confirmed. Sequence and "
                            "length checks skipped."
                        ),
                        evidence=evidence
                    )
                )

                continue

            start = parsed["start_chainage"]
            end = parsed["end_chainage"]

            # VAL-011: Invalid sequence.
            if end < start:

                observations.append(
                    make_observation(
                        rule_id="VAL-011",
                        description=(
                            f"End chainage {end} m "
                            f"precedes start chainage "
                            f"{start} m."
                        ),
                        evidence=evidence,
                        expected_value=float(start),
                        actual_value=float(end),
                        difference=float(end - start)
                    )
                )

                continue

            calculated_length = end - start

            # Use section length where available.
            length_facts = facts.get(
                "section_length", []
            )

            # Project length is applicable only
            # to the explicitly identified project.
            if (
                not length_facts
                and section_id == "PROJECT"
            ):
                length_facts = facts.get(
                    "project_length", []
                )

            if len(length_facts) != 1:

                observations.append(
                    make_observation(
                        rule_id="VAL-013",
                        description=(
                            "A unique stated length "
                            "for the chainage scope "
                            "is unavailable."
                        ),
                        evidence=evidence + [
                            f.source for f in length_facts
                        ]
                    )
                )

                continue

            length_fact = length_facts[0]

            stated_length = convert_value(
                length_fact.value,
                length_fact.unit,
                "m"
            )

            if (
                stated_length is None
                or stated_length < 0
            ):

                observations.append(
                    make_observation(
                        rule_id="VAL-013",
                        description=(
                            "Stated length is missing "
                            "or has an invalid unit."
                        ),
                        evidence=evidence + [
                            length_fact.source
                        ]
                    )
                )

                continue

            difference = (
                stated_length - calculated_length
            )

            # VAL-012: Length reconciliation.
            if abs(difference) > CHAINAGE_TOLERANCE:

                observations.append(
                    make_observation(
                        rule_id="VAL-012",
                        description=(
                            f"Chainage-derived length: "
                            f"{calculated_length} m. "
                            f"Stated length: "
                            f"{stated_length} m. "
                            f"Difference: "
                            f"{difference} m."
                        ),
                        expected_value=float(
                            calculated_length
                        ),
                        actual_value=float(
                            stated_length
                        ),
                        difference=float(difference),
                        evidence=evidence + [
                            length_fact.source
                        ]
                    )
                )

    return observations
