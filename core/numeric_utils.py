
"""
Numerical normalization utilities for DPR Insight AI.

Handles common numerical formats found in
Indian engineering documents, PDFs and Excel files.
"""

import re

from decimal import Decimal, InvalidOperation


MISSING_VALUES = {
    "",
    "-",
    "--",
    "—",
    "–",
    "na",
    "n/a",
    "nan",
    "nil",
    "none",
    "null",
    "not available",
    "not applicable",
}


def is_missing(value) -> bool:
    """
    Determine whether a value represents missing data.
    """

    if value is None:
        return True

    if isinstance(value, str):
        return value.strip().casefold() in MISSING_VALUES

    if isinstance(value, (float, Decimal)):
        try:
            return Decimal(str(value)).is_nan()
        except (InvalidOperation, ValueError):
            return False

    return False


def numeric_value(value):
    """
    Convert a numerical value into Decimal.

    Returns None if conversion is not possible.
    """

    if is_missing(value) or isinstance(value, bool):
        return None

    if isinstance(value, str):

        value = value.strip()

        # Remove supported currency prefixes.
        value = re.sub(
            r"^(?:₹|INR\b|Rs\.?)\s*",
            "",
            value,
            flags=re.IGNORECASE
        ).strip()

        # Handle accounting-style negative numbers.
        if value.startswith("(") and value.endswith(")"):
            value = "-" + value[1:-1].strip()

        # Normalize the Unicode minus sign.
        value = value.replace("−", "-")

        # Validate Indian or international comma grouping.
        if "," in value:

            international = (
                r"[+-]?\d{1,3}"
                r"(?:,\d{3})+(?:\.\d+)?"
            )

            indian = (
                r"[+-]?\d{1,2}"
                r"(?:,\d{2})*,\d{3}(?:\.\d+)?"
            )

            if not (
                re.fullmatch(international, value)
                or re.fullmatch(indian, value)
            ):
                return None

            value = value.replace(",", "")

    try:

        number = Decimal(str(value))

        if not number.is_finite():
            return None

        return number

    except (InvalidOperation, ValueError, TypeError):
        return None


def calculate_difference(expected, actual):
    """
    Calculate actual minus expected.
    """

    expected = numeric_value(expected)
    actual = numeric_value(actual)

    if expected is None or actual is None:
        return None

    return actual - expected


def values_match(
    first,
    second,
    tolerance=Decimal("0.01")
) -> bool:
    """
    Compare numerical values using an absolute tolerance.
    """

    first = numeric_value(first)
    second = numeric_value(second)
    tolerance = numeric_value(tolerance)

    if first is None or second is None:
        return False

    if tolerance is None or tolerance < 0:
        return False

    return abs(first - second) <= tolerance
