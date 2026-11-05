import re
from decimal import Decimal

_CENTS = re.compile(r"[0-9]{1,16}(?:\.[0-9]{1,2})?")


def parse_positive_amount(value: str) -> Decimal:
    if not isinstance(value, str) or not _CENTS.fullmatch(value):
        raise ValueError("Use a decimal string with up to 16 whole digits and 2 decimal places.")
    amount = Decimal(value)
    if amount <= 0:
        raise ValueError("Amount must be greater than zero.")
    return amount


def format_amount(amount: Decimal) -> str:
    return f"{amount:.2f}"
