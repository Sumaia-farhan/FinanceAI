from datetime import date, datetime
from hashlib import sha256
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from fastapi.responses import Response as ImageResponse
from pydantic import BaseModel, ConfigDict, StringConstraints
from sqlalchemy import text

from app.ai.openrouter import OpenRouter
from app.api.responses import Response
from app.database.session import Database
from app.integrations.storage import PrivateStorage, StorageError
from app.modules.auth.security import CurrentIdentity
from app.modules.categories.service import category_for_workspace
from app.modules.organizations.models import Organization
from app.modules.organizations.service import require_membership
from app.modules.receipts.images import MAX_BYTES, sanitize_image
from app.modules.transactions.repository import create_transaction
from app.modules.transactions.schemas import Amount
from app.shared.money import parse_positive_amount

router = APIRouter(prefix="/organizations/{org_id}/receipts", tags=["receipts"])
FIELDS = "id, mime_type, bytes, status, failure_code, created_at, extracted_data, transaction_id"


class Receipt(BaseModel):
    id: UUID
    mime_type: str
    bytes: int
    status: str
    failure_code: str | None
    created_at: datetime
    extracted_data: dict | None
    transaction_id: UUID | None


@router.get("")
def list_receipts(org_id: UUID, identity: CurrentIdentity, database: Database) -> Response[list[Receipt]]:
    require_membership(database, org_id, identity.user_id)
    rows = database.execute(text(
        f"SELECT {FIELDS} FROM finance.receipts WHERE org_id = :org "
        "ORDER BY created_at DESC, id DESC LIMIT 100"
    ), {"org": org_id}).mappings()
    return Response(data=[Receipt.model_validate(row) for row in rows])


@router.post("", status_code=202)
def upload_receipt(
    org_id: UUID, identity: CurrentIdentity, database: Database, request: Request,
    image: Annotated[UploadFile, File()],
) -> Response[Receipt]:
    storage = PrivateStorage(request.app.state.settings, request.app.state.auth_client)
    with database.begin():
        require_membership(database, org_id, identity.user_id, roles=("owner", "member"))
        if image.size is not None and image.size > MAX_BYTES:
            raise HTTPException(413, "Choose an image up to 5 MB.")
        contents = image.file.read(MAX_BYTES + 1)
        if len(contents) > MAX_BYTES:
            raise HTTPException(413, "Choose an image up to 5 MB.")
        try:
            blob, mime = sanitize_image(contents)
        except ValueError as error:
            raise HTTPException(422, str(error)) from error

        receipt_id = uuid4()
        key = f"{org_id}/{receipt_id}/original"
        digest = sha256(blob).hexdigest()
        fields = {
            "id": receipt_id, "org": org_id, "key": key, "mime": mime, "size": len(blob),
            "digest": digest, "actor": identity.user_id,
        }
        row = database.execute(text(
            "INSERT INTO finance.receipts (id, org_id, object_key, mime_type, bytes, sha256, uploaded_by) "
            "VALUES (:id,:org,:key,:mime,:size,:digest,:actor) "
            f"ON CONFLICT (org_id,sha256) DO NOTHING RETURNING {FIELDS}"
        ), fields).mappings().first()
        if row is None:
            existing = database.execute(text(
                f"SELECT {FIELDS} FROM finance.receipts WHERE org_id = :org AND sha256 = :digest"
            ), fields).mappings().one()
            return Response(data=Receipt.model_validate(existing))
        try:
            storage.upload(key, blob, mime)
        except StorageError as error:
            raise HTTPException(503, "Private receipt storage is unavailable.") from error
        try:
            database.execute(text(
                "INSERT INTO finance.jobs (org_id,kind,entity_id,created_by) "
                "VALUES (:org,'receipt_prepare',:id,:actor)"
            ), fields)
        except Exception:
            try:
                storage.delete(key)
            except StorageError:
                pass
            raise
        return Response(data=Receipt.model_validate(row))


@router.get("/{receipt_id}/image", response_class=ImageResponse)
def preview_receipt(
    org_id: UUID, receipt_id: UUID, identity: CurrentIdentity, database: Database, request: Request,
) -> ImageResponse:
    require_membership(database, org_id, identity.user_id)
    row = database.execute(text(
        "SELECT object_key, mime_type FROM finance.receipts WHERE org_id = :org AND id = :id"
    ), {"org": org_id, "id": receipt_id}).mappings().first()
    if row is None:
        raise HTTPException(404, "Receipt not found.")
    try:
        blob = PrivateStorage(request.app.state.settings, request.app.state.auth_client).download(row["object_key"])
    except StorageError as error:
        raise HTTPException(503, "Private receipt storage is unavailable.") from error
    return ImageResponse(content=blob, media_type=row["mime_type"], headers={
        "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff",
    })


@router.post("/{receipt_id}/retry", status_code=202)
def retry_receipt(org_id: UUID, receipt_id: UUID, identity: CurrentIdentity, database: Database) -> Response[Receipt]:
    with database.begin():
        require_membership(database, org_id, identity.user_id, roles=("owner", "member"))
        fields = {"org": org_id, "id": receipt_id, "actor": identity.user_id}
        row = database.execute(text(
            f"SELECT {FIELDS} FROM finance.receipts WHERE org_id = :org AND id = :id FOR UPDATE"
        ), fields).mappings().first()
        if row is None:
            raise HTTPException(404, "Receipt not found.")
        if row["status"] != "failed":
            raise HTTPException(409, "Only failed receipts can be retried.")
        database.execute(text(
            "INSERT INTO finance.jobs (org_id,kind,entity_id,created_by) "
            "VALUES (:org,'receipt_prepare',:id,:actor)"
        ), fields)
        queued = database.execute(text(
            "UPDATE finance.receipts SET status='queued',failure_code=NULL,updated_at=now() "
            f"WHERE org_id=:org AND id=:id RETURNING {FIELDS}"
        ), fields).mappings().one()
        return Response(data=Receipt.model_validate(queued))


class Approval(BaseModel):
    model_config = ConfigDict(extra="forbid")

    amount: Amount
    occurred_on: date
    category_id: UUID
    merchant: Annotated[str, StringConstraints(strip_whitespace=True,min_length=1,max_length=150)]


def _locked_receipt(database: Database, fields: dict):
    row = database.execute(text(
        f"SELECT {FIELDS} FROM finance.receipts WHERE org_id=:org AND id=:id FOR UPDATE"
    ), fields).mappings().first()
    if row is None:
        raise HTTPException(404, "Receipt not found.")
    return row


@router.post("/{receipt_id}/extract", status_code=202)
def extract_receipt(
    org_id: UUID, receipt_id: UUID, identity: CurrentIdentity, database: Database, request: Request,
) -> Response[Receipt]:
    with database.begin():
        require_membership(database, org_id, identity.user_id, roles=("owner","member"))
        settings = request.app.state.settings
        if not database.get_one(Organization, org_id).ai_enabled:
            raise HTTPException(403, "AI is disabled for this workspace.")
        if not OpenRouter(settings, request.app.state.auth_client).configured():
            raise HTTPException(503, "Approved AI processing is unavailable.")
        fields = {"org": org_id, "id": receipt_id, "actor": identity.user_id}
        row = _locked_receipt(database, fields)
        if row["status"] not in ("review","failed"):
            raise HTTPException(409, "This receipt cannot be extracted in its current state.")
        database.execute(text(
            "INSERT INTO finance.jobs (org_id,kind,entity_id,created_by) "
            "VALUES (:org,'receipt_extract',:id,:actor)"
        ), fields)
        updated = database.execute(text(
            "UPDATE finance.receipts SET status='queued',failure_code=NULL,updated_at=now() "
            f"WHERE org_id=:org AND id=:id RETURNING {FIELDS}"
        ), fields).mappings().one()
        return Response(data=Receipt.model_validate(updated))


@router.post("/{receipt_id}/approve")
def approve_receipt(
    org_id: UUID, receipt_id: UUID, payload: Approval, identity: CurrentIdentity, database: Database,
) -> Response[Receipt]:
    with database.begin():
        require_membership(database, org_id, identity.user_id, roles=("owner","member"))
        fields = {"org": org_id, "id": receipt_id, "actor": identity.user_id}
        row = _locked_receipt(database, fields)
        if row["status"] == "approved":
            return Response(data=Receipt.model_validate(row))
        if row["status"] not in ("review","failed"):
            raise HTTPException(409, "This receipt cannot be approved in its current state.")
        organization = database.get_one(Organization, org_id)
        if payload.occurred_on < organization.opening_date:
            raise HTTPException(422, "The receipt date cannot precede the workspace opening date.")
        category = category_for_workspace(database, org_id, payload.category_id, lock=True)
        if category.type != "expense" or category.archived_at is not None:
            raise HTTPException(422, "Choose an active expense category.")
        ledger = create_transaction(database, {
            "org_id": org_id, "type": "expense", "amount": parse_positive_amount(payload.amount),
            "currency": organization.currency, "occurred_on": payload.occurred_on,
            "category_id": category.id, "description": f"Receipt from {payload.merchant}",
            "merchant": payload.merchant, "source": "receipt", "created_by": identity.user_id,
        })
        confirmed = database.execute(text(
            "UPDATE finance.receipts SET status='approved',transaction_id=:tx,reviewed_by=:actor,"
            f"reviewed_at=now(),failure_code=NULL,updated_at=now() WHERE org_id=:org AND id=:id RETURNING {FIELDS}"
        ), {**fields, "tx": ledger.id}).mappings().one()
        return Response(data=Receipt.model_validate(confirmed))


@router.post("/{receipt_id}/reject")
def reject_receipt(org_id: UUID, receipt_id: UUID, identity: CurrentIdentity, database: Database) -> Response[Receipt]:
    with database.begin():
        require_membership(database, org_id, identity.user_id, roles=("owner","member"))
        fields = {"org": org_id, "id": receipt_id, "actor": identity.user_id}
        row = _locked_receipt(database, fields)
        if row["status"] == "rejected":
            return Response(data=Receipt.model_validate(row))
        if row["status"] not in ("review","failed"):
            raise HTTPException(409, "This receipt cannot be rejected in its current state.")
        rejected = database.execute(text(
            "UPDATE finance.receipts SET status='rejected',reviewed_by=:actor,reviewed_at=now(),"
            f"updated_at=now() WHERE org_id=:org AND id=:id RETURNING {FIELDS}"
        ), fields).mappings().one()
        return Response(data=Receipt.model_validate(rejected))


class PreviewLink(BaseModel):
    url: str


@router.get("/{receipt_id}/preview")
def signed_preview(
    org_id: UUID, receipt_id: UUID, identity: CurrentIdentity, database: Database, request: Request,
) -> Response[PreviewLink]:
    require_membership(database, org_id, identity.user_id)
    key = database.execute(text(
        "SELECT object_key FROM finance.receipts WHERE org_id=:org AND id=:id"
    ), {"org": org_id, "id": receipt_id}).scalar_one_or_none()
    if key is None:
        raise HTTPException(404, "Receipt not found.")
    try:
        url = PrivateStorage(request.app.state.settings, request.app.state.auth_client).preview_url(key)
    except StorageError as error:
        raise HTTPException(503, "Private receipt storage is unavailable.") from error
    return Response(data=PreviewLink(url=url))
