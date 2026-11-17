from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, text
from sqlalchemy.orm import Session

from app.modules.organizations import repository
from app.modules.organizations.models import Membership, Organization
from app.modules.organizations.schemas import OrganizationCreate, OrganizationUpdate, Role, Workspace


def workspace_view(org: Organization, role: str) -> Workspace:
    return Workspace(
        id=org.id, name=org.name, timezone=org.timezone, currency=org.currency,
        opening_balance=f"{org.opening_balance:.2f}", opening_date=org.opening_date,
        ai_enabled=org.ai_enabled, ai_daily_limit=org.ai_daily_limit, role=role,
    )


def list_workspaces(database: Session, user_id: UUID) -> list[Workspace]:
    memberships = repository.list_memberships(database, user_id)
    organizations = repository.get_organizations(database, [row.org_id for row in memberships])
    return [workspace_view(organizations[row.org_id], row.role) for row in memberships]


def set_audit_actor(database: Session, user_id: UUID) -> None:
    database.execute(text("SELECT set_config('finance.actor_id',:actor,true)"), {"actor": str(user_id)})


def require_membership(
    database: Session, org_id: UUID, user_id: UUID, *, roles: tuple[Role, ...] = (),
) -> Membership:
    membership = repository.find_membership(database, org_id, user_id)
    if membership is None:
        raise HTTPException(404, "Workspace not found.")
    if roles and membership.role not in roles:
        raise HTTPException(403, "Your workspace role does not allow this action.")
    set_audit_actor(database, user_id)
    return membership


def get_workspace(database: Session, org_id: UUID, user_id: UUID) -> Workspace:
    membership = require_membership(database, org_id, user_id)
    return workspace_view(database.get_one(Organization, org_id), membership.role)


def create_workspace(database: Session, user_id: UUID, payload: OrganizationCreate) -> Workspace:
    fields = payload.model_dump()
    fields["opening_balance"] = Decimal(payload.opening_balance)
    with database.begin():
        set_audit_actor(database, user_id)
        org = repository.insert_workspace(database, user_id, fields)
        return workspace_view(org, "owner")


def edit_workspace(
    database: Session, org_id: UUID, user_id: UUID, payload: OrganizationUpdate,
) -> Workspace:
    with database.begin():
        membership = require_membership(database, org_id, user_id, roles=("owner",))
        org = database.get_one(Organization, org_id, with_for_update=True)
        changes = payload.model_dump(exclude_unset=True)
        for key, value in changes.items():
            setattr(org, key, value)
        if changes:
            org.updated_at = func.now()
            database.flush()
        return workspace_view(org, membership.role)
