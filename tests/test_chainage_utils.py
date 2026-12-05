
import unittest

from decimal import Decimal

from core.chainage_utils import (
    parse_chainage,
    calculate_chainage_length,
    format_chainage,
)


class TestChainageUtils(unittest.TestCase):

    def test_standard_chainage(self):
        self.assertEqual(
            parse_chainage("12+500"),
            Decimal("12500")
        )

    def test_zero_chainage(self):
        self.assertEqual(
            parse_chainage("0+000"),
            Decimal("0")
        )

    def test_km_prefix(self):
        self.assertEqual(
            parse_chainage("Km 12+500"),
            Decimal("12500")
        )

    def test_chainage_prefix(self):
        self.assertEqual(
            parse_chainage("Ch. 15+250"),
            Decimal("15250")
        )

    def test_decimal_chainage(self):
        self.assertEqual(
            parse_chainage("12+500.75"),
            Decimal("12500.75")
        )

    def test_numeric_kilometres(self):
        self.assertEqual(
            parse_chainage(12.5, "km"),
            Decimal("12500")
        )

    def test_numeric_metres(self):
        self.assertEqual(
            parse_chainage(12500, "m"),
            Decimal("12500")
        )

    def test_embedded_unit(self):
        self.assertEqual(
            parse_chainage("12.5 km"),
            Decimal("12500")
        )

    def test_unknown_numeric_unit(self):
        self.assertIsNone(
            parse_chainage(12500)
        )

    def test_invalid_chainage(self):
        self.assertIsNone(
            parse_chainage("12+1500")
        )

    def test_negative_chainage(self):
        self.assertIsNone(
            parse_chainage(-500, "m")
        )

    def test_missing_chainage(self):
        self.assertIsNone(
            parse_chainage(None)
        )

    def test_invalid_unit(self):
        self.assertIsNone(
            parse_chainage(100, "kg")
        )

    def test_length_calculation(self):
        self.assertEqual(
            calculate_chainage_length(
                "10+000",
                "20+000"
            ),
            Decimal("10000")
        )

    def test_reverse_chainage(self):
        self.assertIsNone(
            calculate_chainage_length(
                "20+000",
                "10+000"
            )
        )

    def test_format_chainage(self):
        self.assertEqual(
            format_chainage(12500),
            "12+500"
        )

    def test_format_short_chainage(self):
        self.assertEqual(
            format_chainage(1005),
            "1+005"
        )

    def test_format_decimal_chainage(self):
        self.assertEqual(
            format_chainage("1005.25"),
            "1+005.25"
        )


if __name__ == "__main__":
    unittest.main()
