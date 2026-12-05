
import unittest

from decimal import Decimal

from core.numeric_utils import (
    is_missing,
    numeric_value,
    calculate_difference,
    values_match,
)


class TestNumericUtils(unittest.TestCase):

    def test_integer(self):
        self.assertEqual(
            numeric_value(500),
            Decimal("500")
        )

    def test_decimal(self):
        self.assertEqual(
            numeric_value("45.60"),
            Decimal("45.60")
        )

    def test_indian_number_format(self):
        self.assertEqual(
            numeric_value("1,50,000"),
            Decimal("150000")
        )

    def test_international_number_format(self):
        self.assertEqual(
            numeric_value("150,000"),
            Decimal("150000")
        )

    def test_currency_symbol(self):
        self.assertEqual(
            numeric_value("₹ 50,000"),
            Decimal("50000")
        )

    def test_currency_prefix(self):
        self.assertEqual(
            numeric_value("INR 25,000"),
            Decimal("25000")
        )

    def test_extra_spaces(self):
        self.assertEqual(
            numeric_value(" 750 "),
            Decimal("750")
        )

    def test_negative_number(self):
        self.assertEqual(
            numeric_value("-500"),
            Decimal("-500")
        )

    def test_accounting_negative(self):
        self.assertEqual(
            numeric_value("(1,500)"),
            Decimal("-1500")
        )

    def test_zero(self):
        self.assertEqual(
            numeric_value(0),
            Decimal("0")
        )

        self.assertFalse(is_missing(0))

    def test_missing_values(self):

        values = [
            None,
            "",
            " ",
            "N/A",
            "Nil",
            "—",
            "-",
            "Not Available"
        ]

        for value in values:
            with self.subTest(value=value):
                self.assertIsNone(
                    numeric_value(value)
                )

    def test_nan(self):
        self.assertIsNone(
            numeric_value(float("nan"))
        )

    def test_infinity(self):
        self.assertIsNone(
            numeric_value(float("inf"))
        )

    def test_invalid_text(self):
        self.assertIsNone(
            numeric_value("Highway")
        )

    def test_invalid_comma_grouping(self):
        self.assertIsNone(
            numeric_value("12,34")
        )

    def test_boolean(self):
        self.assertIsNone(
            numeric_value(True)
        )

    def test_difference(self):
        self.assertEqual(
            calculate_difference(150000, 160000),
            Decimal("10000")
        )

    def test_matching_values(self):
        self.assertTrue(
            values_match("100.00", "100.005")
        )

    def test_non_matching_values(self):
        self.assertFalse(
            values_match("100", "101")
        )

    def test_missing_comparison(self):
        self.assertFalse(
            values_match(None, 100)
        )


if __name__ == "__main__":
    unittest.main()