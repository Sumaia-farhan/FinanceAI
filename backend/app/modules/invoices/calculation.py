import re
from collections.abc import Iterable
from decimal import ROUND_HALF_UP, Decimal, localcontext

_MAX_MONEY = Decimal("9999999999999999.99")
_CENT = Decimal("0.01")


def parse_quantity(value: str) -> Decimal:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{1,9}(?:\.[0-9]{1,3})?", value):
        raise ValueError("Enter a quantity with up to nine whole digits and three decimal places.")
    quantity = Decimal(value)
    if quantity <= 0:
        raise ValueError("Quantity must be greater than zero.")
    return quantity


def parse_unit_price(value: str) -> Decimal:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{1,16}(?:\.[0-9]{1,2})?", value):
        raise ValueError("Enter a non-negative price with up to 16 whole digits and two decimal places.")
    return Decimal(value)


def calculate_line_total(quantity: Decimal, unit_price: Decimal) -> Decimal:
    with localcontext() as context:
        context.prec = 40
        total = (quantity * unit_price).quantize(_CENT, rounding=ROUND_HALF_UP)
    if total > _MAX_MONEY:
        raise ValueError("Line total exceeds the supported money range.")
    return total


def calculate_invoice_total(line_totals: Iterable[Decimal]) -> Decimal:
    total = sum(line_totals, Decimal("0.00"))
    if total > _MAX_MONEY:
        raise ValueError("Invoice total exceeds the supported money range.")
    return total
