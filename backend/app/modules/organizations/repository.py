from uuid import UUID

from sqlalchemy import insert, select
from sqlalchemy.orm import Session

from app.modules.categories.repository import seed_categories
from app.modules.organizations.models import Membership, Organization



def list_memberships(database: Session, user_id: UUID) -> list[Membership]:
    return list(database.scalars(
        select(Membership).where(Membership.user_id == user_id)
        .order_by(Membership.created_at, Membership.id)
    ))


def find_membership(database: Session, org_id: UUID, user_id: UUID) -> Membership | None:
    return database.scalar(
        select(Membership).where(Membership.org_id == org_id, Membership.user_id == user_id)
    )


def get_organizations(database: Session, org_ids: list[UUID]) -> dict[UUID, Organization]:
    if not org_ids:
        return {}
    rows = database.scalars(select(Organization).where(Organization.id.in_(org_ids)))
    return {row.id: row for row in rows}


def insert_workspace(database: Session, user_id: UUID, fields: dict) -> Organization:
    organization = Organization(**fields)
    database.add(organization)
    database.flush()
    database.execute(insert(Membership).values(org_id=organization.id, user_id=user_id, role="owner"))
    seed_categories(database, organization.id)
    return organization
