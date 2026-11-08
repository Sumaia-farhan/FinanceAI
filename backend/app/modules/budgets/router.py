from datetime import date
from uuid import UUID

from fastapi import APIRouter, Response as EmptyResponse

from app.api.responses import Response
from app.database.session import Database
from app.modules.auth.security import CurrentIdentity
from app.modules.budgets import service
from app.modules.budgets.schemas import BudgetCreate, BudgetUpdate, BudgetView

router = APIRouter(prefix="/organizations/{org_id}/budgets", tags=["budgets"])


@router.get("")
def list_budgets(
    org_id: UUID, identity: CurrentIdentity, database: Database, month: date | None = None,
) -> Response[list[BudgetView]]:
    return Response(data=service.list_budgets(database, org_id, identity.user_id, month))


@router.post("", status_code=201)
def create_budget(
    org_id: UUID, payload: BudgetCreate, identity: CurrentIdentity, database: Database,
) -> Response[BudgetView]:
    return Response(data=service.create_budget(database, org_id, identity.user_id, payload))


@router.patch("/{budget_id}")
def edit_budget(
    org_id: UUID, budget_id: UUID, payload: BudgetUpdate,
    identity: CurrentIdentity, database: Database,
) -> Response[BudgetView]:
    return Response(data=service.edit_budget(database, org_id, identity.user_id, budget_id, payload))


@router.delete("/{budget_id}", status_code=204, response_class=EmptyResponse)
def remove_budget(
    org_id: UUID, budget_id: UUID, identity: CurrentIdentity, database: Database,
) -> EmptyResponse:
    service.remove_budget(database, org_id, identity.user_id, budget_id)
    return EmptyResponse(status_code=204)
