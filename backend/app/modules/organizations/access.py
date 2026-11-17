from datetime import datetime
from hashlib import sha256
from secrets import token_urlsafe
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Response as EmptyResponse
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import text

from app.api.responses import Response
from app.database.session import Database
from app.modules.auth.security import CurrentIdentity
from app.modules.organizations.schemas import Role
from app.modules.organizations.service import require_membership, set_audit_actor

router = APIRouter(tags=["workspace access"])


class InviteInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    role: Literal["member", "viewer"]


class InviteLink(BaseModel):
    token: str
    expires_at: datetime


class AcceptInvite(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: str = Field(min_length=32, max_length=128, pattern=r"^[A-Za-z0-9_-]+$")


class RoleUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Role


class Member(BaseModel):
    id: UUID
    name: str | None
    role: Role


class Joined(BaseModel):
    org_id: UUID


class AuditEvent(BaseModel):
    id: UUID
    entity_type: str
    entity_id: UUID
    action: str
    change_summary: dict
    created_at: datetime


def _owner_lock(database: Database, org_id: UUID, identity: CurrentIdentity) -> None:
    require_membership(database, org_id, identity.user_id, roles=("owner",))
    database.execute(text("SELECT id FROM finance.organizations WHERE id=:org FOR UPDATE"), {"org": org_id})
    require_membership(database, org_id, identity.user_id, roles=("owner",))


@router.post("/organizations/{org_id}/invitations", status_code=201)
def invite(
    org_id: UUID, payload: InviteInput, identity: CurrentIdentity, database: Database,
) -> Response[InviteLink]:
    token = token_urlsafe(32)
    with database.begin():
        _owner_lock(database, org_id, identity)
        params = {"org": org_id, "email": str(payload.email).strip().lower(), "role": payload.role,
                  "actor": identity.user_id, "hash": sha256(token.encode()).hexdigest()}
        database.execute(text(
            "UPDATE finance.invitations SET revoked_at=now() WHERE org_id=:org AND email=:email "
            "AND revoked_at IS NULL AND accepted_at IS NULL"
        ), params)
        expires = database.execute(text(
            "INSERT INTO finance.invitations (org_id,email,role,invited_by,token_hash,expires_at) "
            "VALUES (:org,:email,:role,:actor,:hash,now()+interval '7 days') RETURNING expires_at"
        ), params).scalar_one()
        return Response(data=InviteLink(token=token, expires_at=expires))


@router.post("/invitations/accept")
def accept(payload: AcceptInvite, identity: CurrentIdentity, database: Database) -> Response[Joined]:
    with database.begin():
        params = {"hash": sha256(payload.token.encode()).hexdigest(), "email": identity.email.strip().lower()}
        candidate = database.execute(text(
            "SELECT org_id FROM finance.invitations WHERE token_hash=:hash AND email=:email"
        ), params).scalar_one_or_none()
        if candidate is None:
            raise HTTPException(404, "Invitation not found.")
        database.execute(text("SELECT id FROM finance.organizations WHERE id=:org FOR UPDATE"), {"org": candidate})
        invite = database.execute(text(
            "SELECT id,org_id,role,accepted_at,revoked_at,expires_at>now() AS active "
            "FROM finance.invitations WHERE token_hash=:hash AND email=:email FOR UPDATE"
        ), params).mappings().one()
        if invite["revoked_at"] is not None or not invite["active"]:
            raise HTTPException(409, "This invitation has expired or was replaced.")
        if invite["accepted_at"] is not None:
            existing = database.execute(text(
                "SELECT 1 FROM finance.memberships WHERE org_id=:org AND user_id=:user"
            ), {"org": candidate, "user": identity.user_id}).scalar_one_or_none()
            if existing is None:
                raise HTTPException(409, "This invitation was already used.")
            return Response(data=Joined(org_id=candidate))
        set_audit_actor(database, identity.user_id)
        database.execute(text(
            "INSERT INTO finance.memberships (org_id,user_id,role) VALUES (:org,:user,:role) "
            "ON CONFLICT (org_id,user_id) DO NOTHING"
        ), {"org": candidate, "user": identity.user_id, "role": invite["role"]})
        database.execute(text("UPDATE finance.invitations SET accepted_at=now() WHERE id=:id"),
                         {"id": invite["id"]})
        return Response(data=Joined(org_id=candidate))


@router.get("/organizations/{org_id}/members")
def members(org_id: UUID, identity: CurrentIdentity, database: Database) -> Response[list[Member]]:
    require_membership(database, org_id, identity.user_id, roles=("owner",))
    rows = database.execute(text("""
        SELECT m.id,p.full_name AS name,m.role FROM finance.memberships m
        LEFT JOIN finance.profiles p ON p.id=m.user_id
        WHERE m.org_id=:org ORDER BY m.created_at,m.id
    """), {"org": org_id}).mappings()
    return Response(data=[Member.model_validate(row) for row in rows])


def _membership_change(
    database: Database, org_id: UUID, identity: CurrentIdentity, member_id: UUID, role: Role | None,
) -> None:
    _owner_lock(database, org_id, identity)
    params = {"org": org_id, "id": member_id, "role": role}
    before = database.execute(text(
        "SELECT role FROM finance.memberships WHERE org_id=:org AND id=:id"
    ), params).scalar_one_or_none()
    if before is None:
        raise HTTPException(404, "Workspace membership not found.")
    if before == "owner" and role != "owner":
        count = database.execute(text(
            "SELECT count(*) FROM finance.memberships WHERE org_id=:org AND role='owner'"
        ), params).scalar_one()
        if count == 1:
            raise HTTPException(409, "The workspace must retain at least one owner.")
    if role is None:
        database.execute(text("DELETE FROM finance.memberships WHERE org_id=:org AND id=:id"), params)
    elif before != role:
        database.execute(text(
            "UPDATE finance.memberships SET role=:role,updated_at=now() WHERE org_id=:org AND id=:id"
        ), params)


@router.patch("/organizations/{org_id}/members/{member_id}", status_code=204, response_class=EmptyResponse)
def change_member(
    org_id: UUID, member_id: UUID, payload: RoleUpdate, identity: CurrentIdentity, database: Database,
) -> EmptyResponse:
    with database.begin():
        _membership_change(database, org_id, identity, member_id, payload.role)
    return EmptyResponse(status_code=204)


@router.delete("/organizations/{org_id}/members/{member_id}", status_code=204, response_class=EmptyResponse)
def remove_member(
    org_id: UUID, member_id: UUID, identity: CurrentIdentity, database: Database,
) -> EmptyResponse:
    with database.begin():
        _membership_change(database, org_id, identity, member_id, None)
    return EmptyResponse(status_code=204)


@router.get("/organizations/{org_id}/audit")
def audit_log(org_id: UUID, identity: CurrentIdentity, database: Database) -> Response[list[AuditEvent]]:
    require_membership(database, org_id, identity.user_id, roles=("owner",))
    rows = database.execute(text("""
        SELECT id,entity_type,entity_id,action,change_summary,created_at
        FROM finance.audit_logs WHERE org_id=:org ORDER BY created_at DESC,id DESC LIMIT 100
    """), {"org": org_id}).mappings()
    return Response(data=[AuditEvent.model_validate(row) for row in rows])
