
"""
Advanced BOQ validation rules for DPR Insight AI.
"""

from decimal import Decimal

from core.schemas import Observation, SourceReference
from core.numeric_utils import numeric_value
from core.unit_utils import convert_value
from rules.rule_registry import get_rule


BOQ_TOTAL_TOLERANCE = Decimal("0.01")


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


def validate_boq_totals(documents):

    observations = []

    for document in documents:

        if (
            document.document_type != "BOQ"
            and not document.boq_items
        ):
            continue

        total_facts = [
            fact
            for fact in document.facts
            if fact.field_name == "boq_total"
        ]

        # A document without an extracted total
        # cannot be reconciled automatically.
        if not total_facts:

            observations.append(
                make_observation(
                    rule_id="VAL-009",
                    description=(
                        "No BOQ total was extracted from "
                        f"{document.document_name}. "
                        "Manual verification is required."
                    ),
                    evidence=[
                        SourceReference(
                            document_name=document.document_name
                        )
                    ],
                    expected_value="Extracted BOQ total"
                )
            )

            continue

        for total_fact in total_facts:

            section = str(
                total_fact.metadata.get("section_id", "")
            )

            items = [
                item
                for item in document.boq_items
                if str(
                    item.metadata.get("section_id", "")
                ) == section
            ]

            evidence = [total_fact.source]

            # Only compare totals explicitly covering
            # the extracted line items.
            if total_fact.metadata.get(
                "scope_complete"
            ) is not True:

                observations.append(
                    make_observation(
                        rule_id="VAL-009",
                        description=(
                            "The scope of the BOQ total "
                            "has not been confirmed. "
                            "Automatic reconciliation skipped."
                        ),
                        evidence=evidence
                    )
                )

                continue

            stated_total = convert_value(
                total_fact.value,
                total_fact.unit,
                "inr"
            )

            if stated_total is None or not items:

                observations.append(
                    make_observation(
                        rule_id="VAL-009",
                        description=(
                            "BOQ total or corresponding "
                            "line items are unavailable "
                            "or invalid."
                        ),
                        evidence=evidence
                    )
                )

                continue

            amounts = [
                numeric_value(item.amount)
                for item in items
            ]

            missing_items = [
                item
                for item, amount in zip(items, amounts)
                if amount is None
            ]

            if missing_items:

                observations.append(
                    make_observation(
                        rule_id="VAL-009",
                        description=(
                            f"{len(missing_items)} BOQ "
                            "line items have missing or "
                            "invalid amounts. Total "
                            "verification is incomplete."
                        ),
                        evidence=evidence + [
                            item.source
                            for item in missing_items
                        ]
                    )
                )

                continue

            calculated_total = sum(
                amounts,
                Decimal("0")
            )

            difference = (
                stated_total - calculated_total
            )

            if abs(difference) > BOQ_TOTAL_TOLERANCE:

                observations.append(
                    make_observation(

                        rule_id="VAL-008",

                        description=(
                            f"BOQ total mismatch in "
                            f"{document.document_name}. "
                            f"Calculated line-item total: "
                            f"INR {calculated_total:,.2f}. "
                            f"Reported total: "
                            f"INR {stated_total:,.2f}. "
                            f"Difference: "
                            f"INR {difference:,.2f}."
                        ),

                        expected_value=float(
                            calculated_total
                        ),

                        actual_value=float(
                            stated_total
                        ),

                        difference=float(difference),

                        evidence=evidence + [
                            item.source
                            for item in items
                        ]
                    )
                )

    return observations
