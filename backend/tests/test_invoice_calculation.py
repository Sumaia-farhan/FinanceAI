from decimal import Decimal
from unittest import TestCase

from app.modules.invoices.calculation import (
    calculate_invoice_total, calculate_line_total, parse_quantity, parse_unit_price,
)


class InvoiceCalculationTests(TestCase):
    def test_rounds_each_line_half_up_before_summing(self):
        half_cent = calculate_line_total(parse_quantity("0.005"), parse_unit_price("1"))
        self.assertEqual(half_cent, Decimal("0.01"))
        self.assertEqual(calculate_invoice_total([half_cent, half_cent]), Decimal("0.02"))

    def test_zero_price_line_is_valid(self):
        self.assertEqual(calculate_line_total(parse_quantity("5.001"), parse_unit_price("0")), Decimal("0.00"))

    def test_invalid_quantity_and_unit_price(self):
        for quantity in ("0", "-1", "0.0001", "1000000000", "NaN", "1e2", 0.1):
            with self.subTest(quantity=quantity), self.assertRaises(ValueError):
                parse_quantity(quantity)
        for price in ("-1", "1.001", "NaN", "10000000000000000", 0.1):
            with self.subTest(price=price), self.assertRaises(ValueError):
                parse_unit_price(price)

    def test_rejects_amounts_outside_storage_range(self):
        maximum = parse_unit_price("9999999999999999.99")
        with self.assertRaises(ValueError):
            calculate_line_total(parse_quantity("2"), maximum)
        with self.assertRaises(ValueError):
            calculate_invoice_total([maximum, Decimal("0.01")])
