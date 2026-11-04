from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from app.modules.auth.router import router as profile_router
from app.modules.organizations.router import router as organizations_router

router = APIRouter(prefix="/api/v1")
router.include_router(profile_router)
router.include_router(organizations_router)


class HealthResponse(BaseModel):
    status: Literal["ok"]


@router.get("/health", tags=["system"])
def health() -> HealthResponse:
    return HealthResponse(status="ok")
