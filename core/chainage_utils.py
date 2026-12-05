
"""
Chainage parsing and calculation utilities
for DPR Insight AI.
"""

import re

from decimal import Decimal

from core.numeric_utils import numeric_value
from core.unit_utils import convert_value


def parse_chainage(value, unit=None):
    """
    Convert chainage into metres.

    Examples:
        12+500       -> 12500
        Km 12+500    -> 12500
        Ch. 12+500   -> 12500
        12.5 km      -> 12500
        12500 m      -> 12500

    Plain numerical values require an explicit unit.
    """

    if value is None:
        return None

    if isinstance(value, str):

        text = value.strip().casefold()

        # Remove common chainage prefixes.
        text = re.sub(
            r"^(?:chainage|ch\.?|km)\s*[:.]?\s*",
            "",
            text
        ).strip()

        # Handle chainage in kilometre+metre format.
        if "+" in text:

            match = re.fullmatch(
                r"(\d+)\s*\+\s*"
                r"(\d{1,3}(?:\.\d+)?)",
                text
            )

            if not match:
                return None

            kilometres = Decimal(match.group(1))
            metres = Decimal(match.group(2))

            if metres >= 1000:
                return None

            return (
                kilometres * Decimal("1000")
                + metres
            )

        # Handle values with explicit embedded units.
        match = re.fullmatch(
            r"(\d+(?:\.\d+)?)\s*(km|m)",
            value.strip().casefold()
        )

        if match:

            return convert_value(
                match.group(1),
                match.group(2),
                "m"
            )

    # Handle numerical values with a supplied unit.
    if unit is None:
        return None

    number = numeric_value(value)

    if number is None or number < 0:
        return None

    return convert_value(
        number,
        unit,
        "m"
    )


def calculate_chainage_length(
    start_chainage,
    end_chainage,
    start_unit=None,
    end_unit=None
):
    """
    Calculate section length in metres.

    Returns None when chainage is invalid
    or the end precedes the start.
    """

    start = parse_chainage(
        start_chainage,
        start_unit
    )

    end = parse_chainage(
        end_chainage,
        end_unit
    )

    if start is None or end is None:
        return None

    if end < start:
        return None

    return end - start


def format_chainage(value_in_metres):
    """
    Convert metres into km+metre notation.
    """

    value = numeric_value(value_in_metres)

    if value is None or value < 0:
        return None

    kilometres = int(
        value // Decimal("1000")
    )

    metres = value % Decimal("1000")

    metre_text = format(metres, "f")

    whole, separator, fraction = (
        metre_text.partition(".")
    )

    result = (
        f"{kilometres}+{whole.zfill(3)}"
    )

    fraction = fraction.rstrip("0")

    if fraction:
        result += f".{fraction}"

    return result
