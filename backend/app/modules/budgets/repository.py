from datetime import date
from uuid import UUID

from sqlalchemy import delete, select, text, update
from sqlalchemy.orm import Session

from app.modules.budgets.models import Budget
from app.modules.budgets.queries import BUDGET_USAGE_SQL
from app.modules.budgets.schemas import BudgetView
from app.shared.money import format_amount


def find_budget(
    database: Session, org_id: UUID, budget_id: UUID, *, lock: bool = False,
) -> Budget | None:
    query = select(Budget).where(Budget.org_id == org_id, Budget.id == budget_id)
    return database.scalar(query.with_for_update() if lock else query)


def insert_budget(database: Session, **fields) -> Budget:
    budget = Budget(**fields)
    database.add(budget)
    database.flush()
    return budget


def update_budget(database: Session, org_id: UUID, budget_id: UUID, **fields) -> None:
    database.execute(
        update(Budget).where(Budget.org_id == org_id, Budget.id == budget_id).values(**fields),
    )


def delete_budget(database: Session, org_id: UUID, budget_id: UUID) -> bool:
    result = database.execute(
        delete(Budget).where(Budget.org_id == org_id, Budget.id == budget_id).returning(Budget.id),
    )
    return result.scalar_one_or_none() is not None


def read_usage(
    database: Session, org_id: UUID, month: date, budget_id: UUID | None = None,
) -> list[BudgetView]:
    rows = database.execute(
        text(BUDGET_USAGE_SQL), {"org_id": org_id, "month": month, "budget_id": budget_id},
    ).mappings()
    return [BudgetView.model_validate({
        **row, "limit_amount": format_amount(row["limit_amount"]),
        "spent": format_amount(row["spent"]), "remaining": format_amount(row["remaining"]),
        "usage_percent": format_amount(row["usage_percent"]),
    }) for row in rows]
