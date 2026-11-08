import csv
import io
import unicodedata
from collections.abc import Iterable


def safe_text(value: str | None) -> str:
    if not value:
        return ""
    first = unicodedata.normalize("NFKC", value).lstrip()[:1]
    if first in ("=", "+", "-", "@"):
        return "\t" + value
    if value.startswith(("\t", "\r", "\n")):
        return "'" + value
    return value


def render_csv(rows: Iterable[tuple[str, ...]]) -> str:
    output = io.StringIO(newline="")
    writer = csv.writer(output, quoting=csv.QUOTE_ALL, lineterminator="\r\n")
    writer.writerow(("id", "occurred_on", "type", "amount", "currency", "category",
                     "description", "merchant", "source", "status"))
    writer.writerows(rows)
    return output.getvalue()
