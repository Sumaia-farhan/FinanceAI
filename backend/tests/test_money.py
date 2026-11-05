from decimal import Decimal
from unittest import TestCase

from app.shared.money import format_amount, parse_positive_amount


class MoneyTests(TestCase):
    def test_sum_of_cents_is_exact(self):
        total = parse_positive_amount("0.10") + parse_positive_amount("0.20")
        self.assertEqual(total, Decimal("0.30"))
        self.assertEqual(format_amount(total), "0.30")

    def test_preserves_maximum_precision(self):
        self.assertEqual(
            format_amount(parse_positive_amount("9999999999999999.99")),
            "9999999999999999.99",
        )
        self.assertEqual(format_amount(parse_positive_amount("12.5")), "12.50")

    def test_rejects_float_excess_scale_and_invalid_amounts(self):
        for invalid in (0.1, 1, "0.001", "0.00", "-1.00", "1e3", "NaN", "10000000000000000"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                parse_positive_amount(invalid)
