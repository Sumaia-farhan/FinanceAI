import csv
import io
from unittest import TestCase

from app.modules.reports.csv_output import export_snapshot


class ReportCsvTests(TestCase):
    def test_snapshot_export_is_deterministic(self):
        metrics = {
            "summary": {"from_date": "2026-01-01", "to_date": "2026-01-31", "currency": "USD",
                        "income": "10.00", "expenses": "1.23", "net_cash": "8.77",
                        "closing_cash": "108.77", "outstanding": "0.00"},
            "categories": [{"category_id": "category", "name": "=Office", "amount": "1.23"}],
        }
        exported = export_snapshot(metrics)
        self.assertEqual(exported, export_snapshot(metrics))
        rows = list(csv.DictReader(io.StringIO(exported)))
        self.assertEqual(rows[2]["amount"], "8.77")
        self.assertEqual(rows[-1]["label"], "\t=Office")
        self.assertEqual(rows[-1]["amount"], "1.23")
