import csv
import io

from app.modules.transactions.csv_export import safe_text


def export_snapshot(metrics: dict) -> str:
    summary = metrics["summary"]
    currency = summary["currency"]
    start, end = summary["from_date"], summary["to_date"]
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, quoting=csv.QUOTE_ALL, lineterminator="\r\n")
    writer.writerow(("section", "metric", "label", "currency", "from", "to", "amount"))
    for name, label in (
        ("income", "Income"), ("expenses", "Expenses"), ("net_cash", "Net cash flow"),
        ("closing_cash", "Closing cash"), ("outstanding", "Invoice outstanding"),
    ):
        writer.writerow(("summary", name, label, currency, start, end, summary.get(name)))
    for category in metrics["categories"]:
        writer.writerow((
            "expense_category", category["category_id"] or "uncategorized",
            safe_text(category["name"]), currency, start, end, category["amount"],
        ))
    return stream.getvalue()
