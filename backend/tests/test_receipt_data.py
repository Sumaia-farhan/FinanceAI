from unittest import TestCase

from app.ai.receipt_data import receipt_draft


class ReceiptDraftTests(TestCase):
    def test_missing_fields_stay_missing_and_total_remains_exact(self):
        self.assertEqual(receipt_draft({"merchant": None,"date":"2026-01-01","currency":"USD","total":"1.2"}), {
            "merchant": None,"date":"2026-01-01","currency":"USD","total":"1.20",
        })

    def test_model_cannot_add_fields_or_send_invalid_decimals(self):
        valid = {"merchant":"Shop","date":"2026-01-01","currency":"USD","total":"1.20"}
        for output in ({**valid,"approved":True},{**valid,"total":"1.234"},{**valid,"date":"2026-02-30"}):
            with self.subTest(output=output), self.assertRaises(ValueError):
                receipt_draft(output)
