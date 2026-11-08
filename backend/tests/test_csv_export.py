import csv
import io
from unittest import TestCase

from app.modules.transactions.csv_export import render_csv, safe_text


class CsvExportTests(TestCase):
    def test_untrusted_formula_prefixes_are_neutralized(self):
        for value in ("=value", "+value", "-value", "@value", "  =value", "\uff1dvalue"):
            with self.subTest(value=value):
                self.assertEqual(safe_text(value), "\t" + value)
        self.assertTrue(safe_text("\nplain").startswith("'"))

    def test_quoting_keeps_commas_newlines_and_amounts_in_one_cell(self):
        description = 'Office, "supplies"\nSecond line'
        output = render_csv([(
            "id", "2026-03-01", "expense", "9999999999999999.99", "USD", "Office",
            safe_text(description), safe_text("=merchant"), "manual", "posted",
        )])
        records = list(csv.DictReader(io.StringIO(output, newline="")))
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["description"], description)
        self.assertEqual(records[0]["merchant"], "\t=merchant")
        self.assertEqual(records[0]["amount"], "9999999999999999.99")
