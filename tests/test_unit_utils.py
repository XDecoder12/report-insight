
import unittest

from decimal import Decimal

from core.unit_utils import (
    normalize_unit,
    get_unit_dimension,
    are_units_compatible,
    convert_value,
    normalize_measurement,
    compare_measurements,
)


class TestUnitUtils(unittest.TestCase):

    def test_normalize_length_unit(self):
        self.assertEqual(
            normalize_unit("Kilometres"), "km"
        )

    def test_normalize_area_unit(self):
        self.assertEqual(
            normalize_unit("m²"), "m2"
        )

    def test_normalize_volume_unit(self):
        self.assertEqual(
            normalize_unit("m^3"), "m3"
        )

    def test_length_dimension(self):
        self.assertEqual(
            get_unit_dimension("km"), "length"
        )

    def test_kilometres_to_metres(self):
        self.assertEqual(
            convert_value(45.6, "km", "m"),
            Decimal("45600")
        )

    def test_metres_to_kilometres(self):
        self.assertEqual(
            convert_value(45600, "m", "km"),
            Decimal("45.6")
        )

    def test_centimetres_to_metres(self):
        self.assertEqual(
            convert_value(700, "cm", "m"),
            Decimal("7")
        )

    def test_millimetres_to_metres(self):
        self.assertEqual(
            convert_value(250, "mm", "m"),
            Decimal("0.25")
        )

    def test_hectares_to_square_metres(self):
        self.assertEqual(
            convert_value(2, "ha", "m2"),
            Decimal("20000")
        )

    def test_volume_conversion(self):
        self.assertEqual(
            convert_value(1000, "l", "m3"),
            Decimal("1")
        )

    def test_tonnes_to_kilograms(self):
        self.assertEqual(
            convert_value(0.5, "tonnes", "kg"),
            Decimal("500")
        )

    def test_speed_conversion(self):
        self.assertEqual(
            convert_value(20, "m/s", "km/h"),
            Decimal("72")
        )

    def test_time_conversion(self):
        self.assertEqual(
            convert_value(2, "years", "months"),
            Decimal("24")
        )

    def test_currency_conversion(self):
        self.assertEqual(
            convert_value(2, "crore", "lakh"),
            Decimal("200")
        )

    def test_compatible_units(self):
        self.assertTrue(
            are_units_compatible("km", "m")
        )

    def test_incompatible_units(self):
        self.assertFalse(
            are_units_compatible("m", "kg")
        )

    def test_unknown_unit(self):
        self.assertIsNone(
            normalize_unit("unknown")
        )

    def test_invalid_conversion(self):
        self.assertIsNone(
            convert_value(100, "m", "kg")
        )

    def test_normalized_measurement(self):
        self.assertEqual(
            normalize_measurement(45.6, "km"),
            (Decimal("45600"), "m")
        )

    def test_equivalent_measurements(self):
        self.assertTrue(
            compare_measurements(
                45.6, "km",
                45600, "m"
            )
        )

    def test_different_measurements(self):
        self.assertFalse(
            compare_measurements(
                45.6, "km",
                46200, "m"
            )
        )

    def test_incompatible_comparison(self):
        self.assertIsNone(
            compare_measurements(
                10, "m",
                10, "kg"
            )
        )


if __name__ == "__main__":
    unittest.main()
