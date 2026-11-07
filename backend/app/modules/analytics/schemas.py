from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

Bucket = Literal["day", "month"]


class AnalyticsSummary(BaseModel):
    currency: str
    from_date: date
    to_date: date
    income: str
    expenses: str
    net_cash: str
    closing_cash: str | None
    outstanding: str | None = None


class TrendPoint(BaseModel):
    period_start: date
    income: str
    expenses: str


class CategoryTotal(BaseModel):
    category_id: UUID | None
    name: str
    amount: str


class DashboardAnalytics(BaseModel):
    summary: AnalyticsSummary
    trends: list[TrendPoint]
    categories: list[CategoryTotal]
