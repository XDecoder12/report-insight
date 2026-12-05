
"""
Core validation engine for DPR Insight AI.

Executes deterministic validation rules and
returns evidence-linked observations.
"""

from decimal import Decimal

from core.numeric_utils import (
    is_missing,
    numeric_value,
)

from rules.chainage_rules import validate_chainage
from core.unit_utils import normalize_measurement

from core.schemas import (
    DocumentData,
    Observation,
    SourceReference
)

from rules.rule_registry import get_rule

from rules.boq_rules import validate_boq_totals


def create_observation(
    rule_id: str,
    description: str,
    evidence: list[SourceReference],
    expected_value=None,
    actual_value=None,
    difference=None
) -> Observation:

    rule = get_rule(rule_id)

    return Observation(
        rule_id=rule_id,
        category=rule["category"],
        severity=rule["severity"],
        title=rule["title"],
        description=description,
        expected_value=expected_value,
        actual_value=actual_value,
        difference=difference,
        evidence=evidence
    )

# ==============================================
# RULE 1: PROJECT INFORMATION COMPLETENESS
# ==============================================

def validate_project_information(documents):

    observations = []

    required_fields = [
        "project_name",
        "project_length",
        "completion_period"
    ]

    for document in documents:

        if document.document_type != "DPR":
            continue

        for field_name in required_fields:

            matches = [
                fact
                for fact in document.facts
                if fact.field_name == field_name
            ]

            if any(
                not is_missing(fact.value)
                for fact in matches
            ):
                continue

            evidence = [
                fact.source for fact in matches
            ]

            if not evidence:
                evidence = [
                    SourceReference(
                        document_name=document.document_name
                    )
                ]

            observations.append(
                create_observation(
                    rule_id="VAL-001",
                    description=(
                        f"Required field '{field_name}' "
                        f"is unavailable in extracted data. "
                        f"Manual verification is required."
                    ),
                    evidence=evidence,
                    expected_value="Available",
                    actual_value=None
                )
            )

    return observations


# ==============================================
# RULES 2, 4 AND 5: BOQ VALIDATION
# ==============================================

def validate_boq(documents):

    observations = []

    for document in documents:

        for item in document.boq_items:

            values = {
                "quantity": numeric_value(item.quantity),
                "rate": numeric_value(item.rate),
                "amount": numeric_value(item.amount)
            }

            invalid_fields = [
                name
                for name, value in values.items()
                if value is None
            ]

            # VAL-002: Missing or invalid numeric values

            if invalid_fields:

                observations.append(
                    create_observation(
                        rule_id="VAL-002",
                        description=(
                            f"BOQ item {item.item_code} "
                            f"has missing or invalid values: "
                            f"{', '.join(invalid_fields)}."
                        ),
                        evidence=[item.source],
                        expected_value="Valid numeric values",
                        actual_value=invalid_fields
                    )
                )

            # VAL-004: Quantity x rate verification

            else:

                expected = (
                    values["quantity"] * values["rate"]
                )

                actual = values["amount"]

                difference = actual - expected

                tolerance = Decimal("0.01")

                if abs(difference) > tolerance:

                    observations.append(
                        create_observation(
                            rule_id="VAL-004",
                            description=(
                                f"BOQ item {item.item_code}: "
                                f"Calculated amount is "
                                f"{expected:,.2f}, but "
                                f"stated amount is "
                                f"{actual:,.2f}."
                            ),
                            evidence=[item.source],
                            expected_value=float(expected),
                            actual_value=float(actual),
                            difference=float(difference)
                        )
                    )

            # VAL-005: Missing unit

            if is_missing(item.unit):

                observations.append(
                    create_observation(
                        rule_id="VAL-005",
                        description=(
                            f"BOQ item {item.item_code} "
                            f"has no unit of measurement."
                        ),
                        evidence=[item.source],
                        expected_value="Unit of measurement",
                        actual_value=None
                    )
                )

    return observations


# ==============================================
# RULE 3: POTENTIAL DUPLICATE BOQ ENTRIES
# ==============================================

def validate_duplicates(documents):

    observations = []

    for document in documents:

        seen = {}

        for item in document.boq_items:

            if is_missing(item.item_code):
                continue

            key = (
                item.source.sheet_name,
                str(item.metadata.get("section_id", "")),
                item.item_code.strip().casefold(),
                item.description.strip().casefold(),
                str(item.unit or "").strip().casefold(),
                numeric_value(item.quantity),
                numeric_value(item.rate),
                numeric_value(item.amount)
            )

            if key in seen:

                original = seen[key]

                observations.append(
                    create_observation(
                        rule_id="VAL-003",
                        description=(
                            f"BOQ item {item.item_code} "
                            f"appears more than once with "
                            f"identical values. "
                            f"Verify whether repetition "
                            f"is intentional."
                        ),
                        evidence=[
                            original.source,
                            item.source
                        ],
                        expected_value="Unique or justified entry",
                        actual_value=item.item_code
                    )
                )

            else:
                seen[key] = item

    return observations


# ==============================================
# RULES 6 AND 7: CROSS-DOCUMENT VALIDATION
# ==============================================


def validate_cross_document(documents):

    observations = []

    comparable_fields = {
        "project_length": "VAL-006",
        "number_of_lanes": "VAL-007",
        "carriageway_width": "VAL-007",
        "design_speed": "VAL-007"
    }

    expected_units = {
        "project_length": "m",
        "number_of_lanes": "count",
        "carriageway_width": "m",
        "design_speed": "km/h"
    }

    grouped_facts = {}

    for document in documents:

        for fact in document.facts:

            if fact.field_name not in comparable_fields:
                continue

            original_unit = fact.unit

            if (
                is_missing(original_unit)
                and fact.field_name == "number_of_lanes"
            ):
                original_unit = "count"

            normalized_value, base_unit = (
                normalize_measurement(
                    fact.value,
                    original_unit
                )
            )

            if normalized_value is None:
                continue

            if base_unit != expected_units[fact.field_name]:
                continue

            scope = str(
                fact.metadata.get("section_id", "")
            )

            key = (
                fact.field_name,
                base_unit,
                scope
            )

            grouped_facts.setdefault(
                key, []
            ).append(
                (
                    document.document_id,
                    fact,
                    normalized_value
                )
            )

    for key, entries in grouped_facts.items():

        field_name, base_unit, scope = key

        for index, first in enumerate(entries):

            first_doc, first_fact, first_value = first

            for second in entries[index + 1:]:

                second_doc, second_fact, second_value = second

                if first_doc == second_doc:
                    continue

                difference = (
                    second_value - first_value
                )

                if abs(difference) <= Decimal("0.000001"):
                    continue

                first_unit = first_fact.unit or "count"
                second_unit = second_fact.unit or "count"

                observations.append(
                    create_observation(

                        rule_id=comparable_fields[
                            field_name
                        ],

                        description=(
                            f"Potential inconsistency in "
                            f"'{field_name}': "
                            f"{first_fact.value} "
                            f"{first_unit} versus "
                            f"{second_fact.value} "
                            f"{second_unit}. "
                            f"Normalized difference: "
                            f"{abs(difference)} "
                            f"{base_unit}. "
                            f"Confirm equivalent project "
                            f"scope and design conditions."
                        ),

                        evidence=[
                            first_fact.source,
                            second_fact.source
                        ],

                        expected_value=float(
                            first_value
                        ),

                        actual_value=float(
                            second_value
                        ),

                        difference=float(difference)
                    )
                )

    return observations


    for key, entries in grouped_facts.items():

        field_name, unit, scope = key

        for index, first in enumerate(entries):

            first_doc, first_fact, first_value = first

            for second in entries[index + 1:]:

                second_doc, second_fact, second_value = second

                if first_doc == second_doc:
                    continue

                difference = second_value - first_value

                if abs(difference) <= Decimal("0.000001"):
                    continue

                observations.append(
                    create_observation(
                        rule_id=comparable_fields[field_name],
                        description=(
                            f"Potential inconsistency in "
                            f"'{field_name}': "
                            f"{first_value} {unit} versus "
                            f"{second_value} {unit}. "
                            f"Confirm equivalent scope "
                            f"and design conditions."
                        ),
                        evidence=[
                            first_fact.source,
                            second_fact.source
                        ],
                        expected_value=float(first_value),
                        actual_value=float(second_value),
                        difference=float(difference)
                    )
                )

    return observations


# ==============================================
# MAIN VALIDATION ENGINE
# ==============================================



def validate_documents(
    documents: list[DocumentData]
) -> list[Observation]:

    observations = []

    observations.extend(
        validate_project_information(documents)
    )

    observations.extend(
        validate_boq(documents)
    )

    observations.extend(
        validate_duplicates(documents)
    )

    observations.extend(
        validate_cross_document(documents)
    )

    observations.extend(
        validate_boq_totals(documents)
    )

    observations.extend(
        validate_chainage(documents)
    )

    return observations
