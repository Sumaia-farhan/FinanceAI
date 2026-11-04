from datetime import date
from typing import Annotated, Literal
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from babel.numbers import get_currency_precision, is_currency
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

Role = Literal["owner", "member", "viewer"]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Timezone = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Money = Annotated[str, StringConstraints(pattern=r"^-?[0-9]{1,16}(\.[0-9]{1,2})?$")]


def validate_timezone(value: str) -> str:
    try:
        ZoneInfo(value)
    except (ValueError, ZoneInfoNotFoundError) as error:
        raise ValueError("Use an IANA timezone, such as Africa/Nairobi.") from error
    return value


class OrganizationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Name
    timezone: Timezone
    currency: Annotated[str, StringConstraints(pattern=r"^[A-Z]{3}$")] = "USD"
    opening_balance: Money = "0.00"
    opening_date: date

    @field_validator("currency")
    @classmethod
    def currency_has_two_decimal_places(cls, value: str) -> str:
        if value == "XXX" or not is_currency(value) or get_currency_precision(value) != 2:
            raise ValueError("Use an ISO currency with two decimal places.")
        return value

    @field_validator("timezone")
    @classmethod
    def timezone_is_known(cls, value: str) -> str:
        return validate_timezone(value)


class OrganizationUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Name | None = None
    timezone: Timezone | None = None
    ai_enabled: bool | None = None
    ai_daily_limit: Annotated[int, Field(strict=True, ge=0, le=1000)] | None = None

    @field_validator("name", "timezone", "ai_enabled", "ai_daily_limit")
    @classmethod
    def explicitly_null_is_invalid(cls, value, info):
        if value is None:
            raise ValueError("This field cannot be null.")
        return validate_timezone(value) if info.field_name == "timezone" else value


class Workspace(BaseModel):
    id: UUID
    name: str
    timezone: str
    currency: str
    opening_balance: str
    opening_date: date
    ai_enabled: bool
    ai_daily_limit: int
    role: Role
