from datetime import date
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, StringConstraints
from pydantic import model_validator

from app.modules.invoices.calculation import (
    calculate_invoice_total, calculate_line_total, parse_quantity, parse_unit_price,
)
from app.modules.transactions.schemas import Amount
from app.shared.money import format_amount

InvoiceStatus = Literal["draft", "issued", "void"]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
Notes = Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)]
Email = Annotated[EmailStr, Field(max_length=254)]


def normalize_quantity(value: str) -> str:
    return f"{parse_quantity(value):.3f}"


def normalize_price(value: str) -> str:
    return format_amount(parse_unit_price(value))


class ItemInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: Description
    quantity: Annotated[str, StringConstraints(strict=True), AfterValidator(normalize_quantity)]
    unit_price: Annotated[str, StringConstraints(strict=True), AfterValidator(normalize_price)]

    @model_validator(mode="after")
    def validate_total(self) -> Self:
        calculate_line_total(parse_quantity(self.quantity), parse_unit_price(self.unit_price))
        return self


Items = Annotated[list[ItemInput], Field(min_length=1, max_length=100)]


class DraftInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    customer_name: Name
    customer_email: Email | None = None
    due_on: date
    notes: Notes | None = None
    items: Items

    @model_validator(mode="after")
    def validate_total(self) -> Self:
        total_for_items(self.items)
        return self


class DraftUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    customer_name: Name | None = None
    customer_email: Email | None = None
    due_on: date | None = None
    notes: Notes | None = None
    items: Items | None = None

    @model_validator(mode="after")
    def validate_patch(self) -> Self:
        for name in ("customer_name", "due_on", "items"):
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"{name} cannot be null.")
        if self.items is not None:
            total_for_items(self.items)
        return self


def total_for_items(items: list[ItemInput]):
    return calculate_invoice_total(
        calculate_line_total(parse_quantity(item.quantity), parse_unit_price(item.unit_price))
        for item in items
    )


class InvoiceFilters(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    status: InvoiceStatus | None = None
    overdue: bool | None = None
    q: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)] | None = None
    from_date: date | None = Field(default=None, alias="from")
    to_date: date | None = Field(default=None, alias="to")
    page: int = Field(default=1, ge=1, le=1_000_000)
    limit: int = Field(default=25, ge=1, le=100)

    @model_validator(mode="after")
    def validate_range(self) -> Self:
        if self.from_date and self.to_date and not 0 <= (self.to_date - self.from_date).days < 366:
            raise ValueError("Choose an ordered due date range of at most 366 inclusive days.")
        return self


class InvoiceSummary(BaseModel):
    id: UUID
    invoice_no: str
    customer_name: str
    customer_email: str | None
    issued_on: date | None
    due_on: date
    currency: str
    status: InvoiceStatus
    total: str
    paid: str
    outstanding: str
    overdue: bool


class ItemView(BaseModel):
    id: UUID
    position: int
    description: str
    quantity: str
    unit_price: str
    line_total: str


class PaymentInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    amount: Amount
    paid_on: date
    reference: Name | None = None


class VoidInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: Description


class PaymentView(BaseModel):
    id: UUID
    transaction_id: UUID
    paid_on: date
    amount: str
    reference: str | None
    status: Literal["posted", "void"]


class InvoiceDetail(InvoiceSummary):
    notes: str | None
    items: list[ItemView]
    payments: list[PaymentView]
