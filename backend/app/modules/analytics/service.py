from datetime import date, datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.modules.analytics import repository
from app.modules.analytics.schemas import Bucket, DashboardAnalytics
from app.modules.categories.schemas import CategoryType
from app.modules.organizations.models import Organization
from app.modules.organizations.service import require_membership


def read_analytics(
    database: Session, org_id: UUID, user_id: UUID, from_date: date | None, to_date: date | None,
    *, bucket: Bucket = "month", category_type: CategoryType = "expense",
) -> DashboardAnalytics:
    require_membership(database, org_id, user_id)
    if from_date is None and to_date is None:
        organization = database.get_one(Organization, org_id)
        to_date = datetime.now(ZoneInfo(organization.timezone)).date()
        from_date = to_date.replace(day=1)
    if from_date is None or to_date is None or not 0 <= (to_date - from_date).days < 366:
        raise HTTPException(422, "Choose a start and end date covering at most 366 inclusive days.")
    return repository.read_dashboard(database, org_id, from_date, to_date, bucket, category_type)
