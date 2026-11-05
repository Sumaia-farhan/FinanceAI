from uuid import UUID

from fastapi import APIRouter

from app.api.responses import Response
from app.database.session import Database
from app.modules.auth.security import CurrentIdentity
from app.modules.categories import service
from app.modules.categories.schemas import CategoryCreate, CategoryType, CategoryUpdate, CategoryView

router = APIRouter(prefix="/organizations/{org_id}/categories", tags=["categories"])


@router.get("")
def list_categories(
    org_id: UUID, identity: CurrentIdentity, database: Database,
    type: CategoryType | None = None, include_archived: bool = False,
) -> Response[list[CategoryView]]:
    return Response(data=service.list_categories(
        database, org_id, identity.user_id, type, include_archived,
    ))


@router.post("", status_code=201)
def create_category(
    org_id: UUID, payload: CategoryCreate, identity: CurrentIdentity, database: Database,
) -> Response[CategoryView]:
    return Response(data=service.create_category(database, org_id, identity.user_id, payload))


@router.get("/{category_id}")
def get_category(
    org_id: UUID, category_id: UUID, identity: CurrentIdentity, database: Database,
) -> Response[CategoryView]:
    return Response(data=service.read_category(database, org_id, identity.user_id, category_id))


@router.patch("/{category_id}")
def update_category(
    org_id: UUID, category_id: UUID, payload: CategoryUpdate,
    identity: CurrentIdentity, database: Database,
) -> Response[CategoryView]:
    return Response(data=service.edit_category(
        database, org_id, identity.user_id, category_id, payload,
    ))
