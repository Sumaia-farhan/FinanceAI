from uuid import UUID

from fastapi import APIRouter

from app.api.responses import Response
from app.database.session import Database
from app.modules.auth.security import CurrentIdentity
from app.modules.organizations import service
from app.modules.organizations.schemas import OrganizationCreate, OrganizationUpdate, Workspace

router = APIRouter(prefix="/organizations", tags=["organizations"])


@router.get("")
def list_organizations(identity: CurrentIdentity, database: Database) -> Response[list[Workspace]]:
    return Response(data=service.list_workspaces(database, identity.user_id))


@router.post("", status_code=201)
def create_organization(
    payload: OrganizationCreate, identity: CurrentIdentity, database: Database,
) -> Response[Workspace]:
    return Response(data=service.create_workspace(database, identity.user_id, payload))


@router.get("/{org_id}")
def get_organization(
    org_id: UUID, identity: CurrentIdentity, database: Database,
) -> Response[Workspace]:
    return Response(data=service.get_workspace(database, org_id, identity.user_id))


@router.patch("/{org_id}")
def update_organization(
    org_id: UUID, payload: OrganizationUpdate, identity: CurrentIdentity, database: Database,
) -> Response[Workspace]:
    return Response(data=service.edit_workspace(database, org_id, identity.user_id, payload))
