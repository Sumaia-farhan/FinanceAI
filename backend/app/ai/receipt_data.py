import re
from datetime import date

from app.shared.money import format_amount, parse_positive_amount


def receipt_draft(value: dict) -> dict:
    if set(value) != {"merchant","date","currency","total"}:
        raise ValueError("Unexpected receipt fields.")
    merchant, day, currency, total = (value[key] for key in ("merchant","date","currency","total"))
    if merchant is not None and (not isinstance(merchant,str) or not 1<=len(merchant.strip())<=150):
        raise ValueError("Invalid merchant.")
    if day is not None and (not isinstance(day,str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}",day)):
        raise ValueError("Invalid date.")
    if currency is not None and (not isinstance(currency,str) or not re.fullmatch(r"[A-Z]{3}",currency)):
        raise ValueError("Invalid currency.")
    return {"merchant": merchant.strip() if merchant else None,
            "date": date.fromisoformat(day).isoformat() if day else None, "currency": currency,
            "total": format_amount(parse_positive_amount(total)) if total is not None else None}


