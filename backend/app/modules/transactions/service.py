import json
from datetime import UTC, date, datetime
from hashlib import sha256
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.modules.categories.service import category_for_workspace
from app.modules.organizations.models import Organization
from app.modules.organizations.service import require_membership
from app.modules.transactions import repository
from app.modules.transactions.csv_export import render_csv, safe_text
from app.modules.transactions.models import Transaction
from app.modules.transactions.schemas import (
    Pagination, TransactionCreate, TransactionFilters, TransactionUpdate, TransactionView,
)
from app.shared.money import format_amount, parse_positive_amount


def view(row: Transaction) -> TransactionView:
    return TransactionView.model_validate(row, from_attributes=True)


def _validated_view(row: Transaction) -> TransactionView:
    fields = {name: getattr(row, name) for name in TransactionView.model_fields}
    fields["amount"] = format_amount(row.amount)
    return TransactionView.model_validate(fields)


def _transaction(
    database: Session, org_id: UUID, transaction_id: UUID, *, lock: bool = False,
) -> Transaction:
    row = repository.get_transaction(database, org_id, transaction_id, lock=lock)
    if row is None:
        raise HTTPException(404, "Transaction not found.")
    return row


def list_transactions(
    database: Session, org_id: UUID, user_id: UUID, filters: TransactionFilters,
) -> tuple[list[TransactionView], Pagination]:
    require_membership(database, org_id, user_id)
    if filters.category_id is not None:
        category_for_workspace(database, org_id, filters.category_id)
    rows, total = repository.list_transactions(database, org_id, filters)
    return [_validated_view(row) for row in rows], Pagination(
        page=filters.page, limit=filters.limit, total=total,
    )


def read_transaction(database: Session, org_id: UUID, user_id: UUID, tx_id: UUID) -> TransactionView:
    require_membership(database, org_id, user_id)
    return _validated_view(_transaction(database, org_id, tx_id))


def create_transaction(
    database: Session, org_id: UUID, user_id: UUID, payload: TransactionCreate, key: str | None,
) -> TransactionView:
    fields = payload.model_dump()
    digest = sha256(
        json.dumps(payload.model_dump(mode="json"), sort_keys=True).encode(),
    ).hexdigest() if key is not None else None

    with database.begin():
        require_membership(database, org_id, user_id, roles=("owner", "member"))
        if key is not None:
            existing = repository.find_by_create_key(database, org_id, user_id, key)
            if existing is not None:
                return _replay(existing, digest)
        org = database.get_one(Organization, org_id)
        _check_date(org, payload.occurred_on)
        _check_category(database, org_id, payload.category_id, payload.type)
        fields.update(
            org_id=org_id, amount=parse_positive_amount(payload.amount), currency=org.currency,
            created_by=user_id, create_key=key, create_hash=digest,
        )
        row = repository.create_transaction(database, fields)
        if row is None and key is not None:
            existing = repository.find_by_create_key(database, org_id, user_id, key)
            if existing is None:
                raise HTTPException(409, "Retry the request with the same idempotency key.")
            return _replay(existing, digest)
        if row is None:
            raise RuntimeError("The transaction insert did not return a row.")
        return _validated_view(row)


def edit_transaction(
    database: Session, org_id: UUID, user_id: UUID, tx_id: UUID, payload: TransactionUpdate,
) -> TransactionView:
    with database.begin():
        require_membership(database, org_id, user_id, roles=("owner", "member"))
        row = _transaction(database, org_id, tx_id, lock=True)
        _require_manual_posted(row)
        changes = payload.model_dump(exclude_unset=True)
        if not changes:
            return _validated_view(row)
        if payload.occurred_on is not None:
            _check_date(database.get_one(Organization, org_id), payload.occurred_on)
        next_type = changes.get("type", row.type)
        next_category = changes.get("category_id", row.category_id)
        if next_category != row.category_id or next_type != row.type:
            _check_category(database, org_id, next_category, next_type)
        if "amount" in changes:
            changes["amount"] = parse_positive_amount(changes["amount"])
        changes["updated_at"] = datetime.now(UTC)
        updated = repository.update_transaction(database, org_id, tx_id, changes)
        return _validated_view(updated)


def void_transaction(
    database: Session, org_id: UUID, user_id: UUID, tx_id: UUID, reason: str,
) -> TransactionView:
    with database.begin():
        require_membership(database, org_id, user_id, roles=("owner", "member"))
        row = _transaction(database, org_id, tx_id, lock=True)
        if row.status == "void" and row.source == "manual" and row.void_reason == reason:
            return _validated_view(row)
        _require_manual_posted(row)
        now = datetime.now(UTC)
        updated = repository.update_transaction(database, org_id, tx_id, {
            "status": "void", "voided_by": user_id, "voided_at": now,
            "void_reason": reason, "updated_at": now,
        })
        return _validated_view(updated)


def _replay(row: Transaction, digest: str | None) -> TransactionView:
    if row.create_hash != digest:
        raise HTTPException(409, "This idempotency key was already used with different data.")
    return _validated_view(row)


def _check_date(org: Organization, occurred_on: date) -> None:
    if occurred_on < org.opening_date:
        raise HTTPException(422, "The transaction date cannot be before the workspace opening date.")


def _check_category(database: Session, org_id: UUID, category_id: UUID | None, kind: str) -> None:
    if category_id is None:
        return
    category = category_for_workspace(database, org_id, category_id, lock=True)
    if category.archived_at is not None or category.type != kind:
        raise HTTPException(422, "Choose an active category matching the transaction type.")


def _require_manual_posted(row: Transaction) -> None:
    if row.source != "manual" or row.status != "posted":
        raise HTTPException(409, "Only posted manual transactions can be changed here.")


def export_transactions(
    database: Session, org_id: UUID, user_id: UUID, filters: TransactionFilters,
) -> str:
    require_membership(database, org_id, user_id)
    if filters.category_id is not None:
        category_for_workspace(database, org_id, filters.category_id)
    maximum = 10_000
    rows = repository.export_transactions(database, org_id, filters, maximum)
    if len(rows) > maximum:
        raise HTTPException(422, "The export has over 10,000 records. Narrow the filters and try again.")
    return render_csv(
        (str(row.id), row.occurred_on.isoformat(), row.type, format_amount(row.amount),
         row.currency, safe_text(category), safe_text(row.description), safe_text(row.merchant),
         row.source, row.status)
        for row, category in rows
    )
