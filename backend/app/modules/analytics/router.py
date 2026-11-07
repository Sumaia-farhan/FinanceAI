from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from app.api.responses import Response
from app.database.session import Database
from app.modules.analytics import service
from app.modules.analytics.schemas import (
    AnalyticsSummary, Bucket, CategoryTotal, DashboardAnalytics, TrendPoint,
)
from app.modules.auth.security import CurrentIdentity
from app.modules.categories.schemas import CategoryType

router = APIRouter(prefix="/organizations/{org_id}/analytics", tags=["analytics"])

FromDate = Annotated[date | None, Query(alias="from")]
ToDate = Annotated[date | None, Query(alias="to")]


@router.get("/dashboard")
def dashboard(
    org_id: UUID, identity: CurrentIdentity, database: Database,
    from_date: FromDate = None, to_date: ToDate = None,
) -> Response[DashboardAnalytics]:
    return Response(data=service.read_analytics(database, org_id, identity.user_id, from_date, to_date))


@router.get("/summary")
def summary(
    org_id: UUID, identity: CurrentIdentity, database: Database,
    from_date: FromDate = None, to_date: ToDate = None,
) -> Response[AnalyticsSummary]:
    analytics = service.read_analytics(database, org_id, identity.user_id, from_date, to_date)
    return Response(data=analytics.summary)


@router.get("/trends")
def trends(
    org_id: UUID, identity: CurrentIdentity, database: Database,
    from_date: FromDate = None, to_date: ToDate = None, group: Bucket = "month",
) -> Response[list[TrendPoint]]:
    analytics = service.read_analytics(
        database, org_id, identity.user_id, from_date, to_date, bucket=group,
    )
    return Response(data=analytics.trends)


@router.get("/categories")
def categories(
    org_id: UUID, identity: CurrentIdentity, database: Database,
    from_date: FromDate = None, to_date: ToDate = None, type: CategoryType = "expense",
) -> Response[list[CategoryTotal]]:
    analytics = service.read_analytics(
        database, org_id, identity.user_id, from_date, to_date, category_type=type,
    )
    return Response(data=analytics.categories)
