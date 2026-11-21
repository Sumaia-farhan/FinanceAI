from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from app.ai.categorize import router as categorize_router
from app.ai.chat import router as chat_router
from app.ai.status import router as ai_status_router
from app.modules.analytics.router import router as analytics_router
from app.modules.auth.router import router as profile_router
from app.modules.budgets.router import router as budgets_router
from app.modules.categories.router import router as categories_router
from app.modules.invoices.router import router as invoices_router
from app.modules.organizations.access import router as access_router
from app.modules.organizations.router import router as organizations_router
from app.modules.receipts.router import router as receipts_router
from app.modules.reports.router import router as reports_router
from app.modules.transactions.router import router as transactions_router

router = APIRouter(prefix="/api/v1")
router.include_router(profile_router)
router.include_router(organizations_router)
router.include_router(categories_router)
router.include_router(transactions_router)
router.include_router(analytics_router)
router.include_router(budgets_router)
router.include_router(invoices_router)
router.include_router(receipts_router)
router.include_router(reports_router)
router.include_router(access_router)
router.include_router(ai_status_router)
router.include_router(chat_router)
router.include_router(categorize_router)


class HealthResponse(BaseModel):
    status: Literal["ok"]


@router.get("/health", tags=["system"])
def health() -> HealthResponse:
    return HealthResponse(status="ok")
