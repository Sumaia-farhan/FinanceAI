from datetime import date, datetime
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import (
    AfterValidator, BaseModel, ConfigDict, Field, StringConstraints, model_validator,
)

from app.modules.categories.schemas import CategoryType
from app.shared.money import format_amount, parse_positive_amount

TransactionStatus = Literal["posted", "void"]
TransactionSource = Literal["manual", "receipt", "invoice_payment"]
Description = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
Merchant = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]


def normalize_amount(value: str) -> str:
    return format_amount(parse_positive_amount(value))


Amount = Annotated[str, StringConstraints(strict=True), AfterValidator(normalize_amount)]


class TransactionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: CategoryType
    amount: Amount
    occurred_on: date
    category_id: UUID | None = None
    description: Description
    merchant: Merchant | None = None


class TransactionUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: CategoryType | None = None
    amount: Amount | None = None
    occurred_on: date | None = None
    category_id: UUID | None = None
    description: Description | None = None
    merchant: Merchant | None = None

    @model_validator(mode="after")
    def validate_patch(self) -> Self:
        required_when_present = self.model_fields_set - {"category_id", "merchant"}
        for field in required_when_present:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null.")
        return self


class TransactionVoid(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: Description


class TransactionFilters(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    from_date: date | None = Field(default=None, alias="from")
    to_date: date | None = Field(default=None, alias="to")
    type: CategoryType | None = None
    category_id: UUID | None = None
    q: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)] | None = None
    status: Literal["posted", "void", "all"] = "posted"
    page: int = Field(default=1, ge=1, le=1_000_000)
    limit: int = Field(default=25, ge=1, le=100)

    @model_validator(mode="after")
    def check_range(self) -> Self:
        if self.from_date is not None and self.to_date is not None:
            days = (self.to_date - self.from_date).days
            if not 0 <= days < 366:
                raise ValueError("Provide an ordered date range of at most 366 inclusive days.")
        return self


class TransactionView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    org_id: UUID
    type: CategoryType
    amount: str
    currency: str
    occurred_on: date
    category_id: UUID | None
    description: str
    merchant: str | None
    source: TransactionSource
    status: TransactionStatus
    created_by: UUID
    voided_at: datetime | None
    voided_by: UUID | None
    void_reason: str | None


class Pagination(BaseModel):
    page: int
    limit: int
    total: int
