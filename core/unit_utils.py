
"""
Unit normalization and conversion utilities
for DPR Insight AI.

Uses Decimal for consistent numerical calculations.
"""

from decimal import Decimal

from core.numeric_utils import numeric_value


UNIT_ALIASES = {

    # Length
    "m": "m",
    "meter": "m",
    "meters": "m",
    "metre": "m",
    "metres": "m",

    "km": "km",
    "kilometer": "km",
    "kilometers": "km",
    "kilometre": "km",
    "kilometres": "km",

    "cm": "cm",
    "centimeter": "cm",
    "centimetre": "cm",

    "mm": "mm",
    "millimeter": "mm",
    "millimetre": "mm",

    # Area
    "m2": "m2",
    "m²": "m2",
    "sqm": "m2",
    "sq m": "m2",
    "sq.m": "m2",

    "km2": "km2",
    "km²": "km2",
    "sq km": "km2",

    "ha": "ha",
    "hectare": "ha",
    "hectares": "ha",

    # Volume
    "m3": "m3",
    "m³": "m3",
    "cum": "m3",
    "cu m": "m3",
    "cubic metre": "m3",
    "cubic meter": "m3",

    "l": "l",
    "litre": "l",
    "liter": "l",
    "litres": "l",
    "liters": "l",

    # Mass
    "kg": "kg",
    "kilogram": "kg",
    "kilograms": "kg",

    "g": "g",
    "gram": "g",
    "grams": "g",

    "t": "t",
    "tonne": "t",
    "tonnes": "t",
    "metric ton": "t",
    "mt": "t",

    # Speed
    "km/h": "km/h",
    "kmph": "km/h",
    "kph": "km/h",
    "m/s": "m/s",

    # Count
    "no": "count",
    "nos": "count",
    "nos.": "count",
    "number": "count",
    "numbers": "count",
    "count": "count",
    "each": "count",

    # Time
    "month": "month",
    "months": "month",
    "year": "year",
    "years": "year",

    # Percentage
    "%": "%",
    "percent": "%",
    "percentage": "%",

    # Currency
    "inr": "inr",
    "rs": "inr",
    "rs.": "inr",
    "₹": "inr",
    "rupees": "inr",
    "lakh": "lakh",
    "lakhs": "lakh",
    "crore": "crore",
    "crores": "crore",
}


# canonical unit -> (dimension, conversion factor)
# Factors convert values into their base units.

UNIT_DEFINITIONS = {

    # Base: metre
    "m": ("length", Decimal("1")),
    "km": ("length", Decimal("1000")),
    "cm": ("length", Decimal("0.01")),
    "mm": ("length", Decimal("0.001")),

    # Base: square metre
    "m2": ("area", Decimal("1")),
    "km2": ("area", Decimal("1000000")),
    "ha": ("area", Decimal("10000")),

    # Base: cubic metre
    "m3": ("volume", Decimal("1")),
    "l": ("volume", Decimal("0.001")),

    # Base: kilogram
    "kg": ("mass", Decimal("1")),
    "g": ("mass", Decimal("0.001")),
    "t": ("mass", Decimal("1000")),

    # Base: kilometres per hour
    "km/h": ("speed", Decimal("1")),
    "m/s": ("speed", Decimal("3.6")),

    # Base: count
    "count": ("count", Decimal("1")),

    # Base: month
    "month": ("time", Decimal("1")),
    "year": ("time", Decimal("12")),

    # Base: percentage points
    "%": ("percentage", Decimal("1")),

    # Base: Indian rupee
    "inr": ("currency", Decimal("1")),
    "lakh": ("currency", Decimal("100000")),
    "crore": ("currency", Decimal("10000000")),
}


BASE_UNITS = {

    "length": "m",
    "area": "m2",
    "volume": "m3",
    "mass": "kg",
    "speed": "km/h",
    "count": "count",
    "time": "month",
    "percentage": "%",
    "currency": "inr",
}


def normalize_unit(unit):

    if unit is None:
        return None

    unit = str(unit).strip().casefold()

    unit = unit.replace("^2", "2")
    unit = unit.replace("^3", "3")

    return UNIT_ALIASES.get(unit)


def get_unit_dimension(unit):

    normalized = normalize_unit(unit)

    if normalized not in UNIT_DEFINITIONS:
        return None

    return UNIT_DEFINITIONS[normalized][0]


def are_units_compatible(first_unit, second_unit):

    first_dimension = get_unit_dimension(first_unit)
    second_dimension = get_unit_dimension(second_unit)

    return (
        first_dimension is not None
        and first_dimension == second_dimension
    )


def convert_value(value, from_unit, to_unit):

    number = numeric_value(value)

    if number is None:
        return None

    from_unit = normalize_unit(from_unit)
    to_unit = normalize_unit(to_unit)

    if (
        from_unit not in UNIT_DEFINITIONS
        or to_unit not in UNIT_DEFINITIONS
    ):
        return None

    from_dimension, from_factor = (
        UNIT_DEFINITIONS[from_unit]
    )

    to_dimension, to_factor = (
        UNIT_DEFINITIONS[to_unit]
    )

    if from_dimension != to_dimension:
        return None

    return number * from_factor / to_factor


def normalize_measurement(value, unit):

    normalized_unit = normalize_unit(unit)

    if normalized_unit not in UNIT_DEFINITIONS:
        return None, None

    dimension = get_unit_dimension(normalized_unit)

    base_unit = BASE_UNITS[dimension]

    converted = convert_value(
        value,
        normalized_unit,
        base_unit
    )

    return converted, base_unit


def compare_measurements(
    first_value,
    first_unit,
    second_value,
    second_unit,
    tolerance=Decimal("0.000001")
):

    if not are_units_compatible(
        first_unit, second_unit
    ):
        return None

    first_number = numeric_value(first_value)

    second_number = convert_value(
        second_value,
        second_unit,
        first_unit
    )

    tolerance = numeric_value(tolerance)

    if (
        first_number is None
        or second_number is None
        or tolerance is None
        or tolerance < 0
    ):
        return None

    return abs(
        first_number - second_number
    ) <= tolerance
