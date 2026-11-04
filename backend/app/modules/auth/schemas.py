from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, HttpUrl, StringConstraints, field_validator

from app.modules.organizations.schemas import Workspace


class ProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
    ] | None = None
    avatar_url: HttpUrl | None = None

    @field_validator("full_name")
    @classmethod
    def name_cannot_be_null(cls, name: str | None) -> str:
        if name is None:
            raise ValueError("Full name cannot be null.")
        return name

    @field_validator("avatar_url")
    @classmethod
    def check_avatar_length(cls, url: HttpUrl | None) -> HttpUrl | None:
        if url is not None and len(str(url)) > 2048:
            raise ValueError("Avatar URL must be at most 2048 characters.")
        return url


class ProfileView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    full_name: str
    avatar_url: str | None


class Account(BaseModel):
    email: str
    profile: ProfileView
    organizations: list[Workspace]
