from datetime import date
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.modules.analytics.queries import DASHBOARD_SQL
from app.modules.analytics.schemas import Bucket, DashboardAnalytics
from app.modules.categories.schemas import CategoryType
from app.shared.money import format_amount


def read_dashboard(
    database: Session, org_id: UUID, from_date: date, to_date: date,
    bucket: Bucket, category_type: CategoryType,
) -> DashboardAnalytics:
    row = database.execute(text(DASHBOARD_SQL), {
        "org_id": org_id, "from_date": from_date, "to_date": to_date,
        "bucket": bucket, "category_type": category_type,
    }).mappings().one()
    return DashboardAnalytics.model_validate({
        "summary": {
            "currency": row["currency"], "from_date": from_date, "to_date": to_date,
            "income": format_amount(row["income"]), "expenses": format_amount(row["expenses"]),
            "net_cash": format_amount(row["net_cash"]), "outstanding": format_amount(row["outstanding"]),
            "closing_cash": (
                format_amount(row["closing_cash"]) if row["closing_cash"] is not None else None
            ),
        },
        "trends": row["trends"],
        "categories": row["categories"],
    })
