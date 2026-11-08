from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator

from app.modules.transactions.schemas import Amount


class BudgetCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category_id: UUID
    month: date
    limit_amount: Amount

    @field_validator("month")
    @classmethod
    def first_day_of_month(cls, value: date) -> date:
        if value.day != 1:
            raise ValueError("Use the first day of the budget month.")
        return value


class BudgetUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    limit_amount: Amount


class BudgetView(BaseModel):
    id: UUID
    category_id: UUID
    category_name: str
    month: date
    currency: str
    limit_amount: str
    spent: str
    remaining: str
    usage_percent: str
    threshold: Literal["on_track", "warning", "reached"]
