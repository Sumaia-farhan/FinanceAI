from datetime import UTC, date, datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.budgets import repository
from app.modules.budgets.schemas import BudgetCreate, BudgetUpdate, BudgetView
from app.modules.categories.service import category_for_workspace
from app.modules.organizations.models import Organization
from app.modules.organizations.service import require_membership
from app.shared.money import parse_positive_amount


def list_budgets(database: Session, org_id: UUID, user_id: UUID, month: date | None) -> list[BudgetView]:
    require_membership(database, org_id, user_id)
    if month is None:
        organization = database.get_one(Organization, org_id)
        month = datetime.now(ZoneInfo(organization.timezone)).date().replace(day=1)
    if month.day != 1:
        raise HTTPException(422, "Use the first day of the budget month.")
    return repository.read_usage(database, org_id, month)


def create_budget(database: Session, org_id: UUID, user_id: UUID, payload: BudgetCreate) -> BudgetView:
    try:
        with database.begin():
            require_membership(database, org_id, user_id, roles=("owner", "member"))
            category = category_for_workspace(database, org_id, payload.category_id, lock=True)
            if category.type != "expense" or category.archived_at is not None:
                raise HTTPException(422, "Choose an active expense category.")
            budget = repository.insert_budget(
                database, org_id=org_id, category_id=category.id, month=payload.month,
                limit_amount=parse_positive_amount(payload.limit_amount), created_by=user_id,
            )
            return repository.read_usage(database, org_id, budget.month, budget.id)[0]
    except IntegrityError as error:
        constraint = getattr(getattr(error.orig, "diag", None), "constraint_name", None)
        if constraint == "budgets_org_category_month_unique":
            raise HTTPException(409, "A budget already exists for this category and month.") from error
        raise


def edit_budget(
    database: Session, org_id: UUID, user_id: UUID, budget_id: UUID, payload: BudgetUpdate,
) -> BudgetView:
    with database.begin():
        require_membership(database, org_id, user_id, roles=("owner", "member"))
        budget = repository.find_budget(database, org_id, budget_id, lock=True)
        if budget is None:
            raise HTTPException(404, "Budget not found.")
        repository.update_budget(
            database, org_id, budget_id, limit_amount=parse_positive_amount(payload.limit_amount),
            updated_at=datetime.now(UTC),
        )
        return repository.read_usage(database, org_id, budget.month, budget_id)[0]


def remove_budget(database: Session, org_id: UUID, user_id: UUID, budget_id: UUID) -> None:
    with database.begin():
        require_membership(database, org_id, user_id, roles=("owner", "member"))
        if not repository.delete_budget(database, org_id, budget_id):
            raise HTTPException(404, "Budget not found.")
