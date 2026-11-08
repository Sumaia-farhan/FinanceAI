from uuid import UUID

from sqlalchemy import func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.modules.categories.models import Category
from app.modules.transactions.models import Transaction
from app.modules.transactions.schemas import TransactionFilters


def get_transaction(
    database: Session, org_id: UUID, transaction_id: UUID, *, lock: bool = False,
) -> Transaction | None:
    query = select(Transaction).where(
        Transaction.org_id == org_id, Transaction.id == transaction_id,
    )
    return database.scalar(query.with_for_update() if lock else query)


def find_by_create_key(
    database: Session, org_id: UUID, user_id: UUID, key: str,
) -> Transaction | None:
    return database.scalar(select(Transaction).where(
        Transaction.org_id == org_id, Transaction.created_by == user_id,
        Transaction.create_key == key,
    ))


def create_transaction(database: Session, fields: dict) -> Transaction | None:
    query = insert(Transaction).values(**fields).returning(Transaction)
    if fields.get("create_key") is not None:
        query = query.on_conflict_do_nothing(constraint="transactions_create_key_unique")
    return database.scalar(query)


def update_transaction(
    database: Session, org_id: UUID, transaction_id: UUID, changes: dict,
) -> Transaction:
    query = (
        update(Transaction)
        .where(Transaction.org_id == org_id, Transaction.id == transaction_id)
        .values(**changes)
        .returning(Transaction)
    )
    return database.scalars(query, execution_options={"populate_existing": True}).one()


def _conditions(org_id: UUID, filters: TransactionFilters) -> list:
    conditions = [Transaction.org_id == org_id]
    if filters.from_date is not None:
        conditions.append(Transaction.occurred_on >= filters.from_date)
    if filters.to_date is not None:
        conditions.append(Transaction.occurred_on <= filters.to_date)
    if filters.type is not None:
        conditions.append(Transaction.type == filters.type)
    if filters.category_id is not None:
        conditions.append(Transaction.category_id == filters.category_id)
    if filters.status != "all":
        conditions.append(Transaction.status == filters.status)
    if filters.q is not None:
        conditions.append(or_(
            Transaction.description.icontains(filters.q, autoescape=True),
            Transaction.merchant.icontains(filters.q, autoescape=True),
        ))
    return conditions


def _ordered(query):
    return query.order_by(
        Transaction.occurred_on.desc(), Transaction.created_at.desc(), Transaction.id.desc(),
    )


def list_transactions(
    database: Session, org_id: UUID, filters: TransactionFilters,
) -> tuple[list[Transaction], int]:
    conditions = _conditions(org_id, filters)
    total = database.scalar(select(func.count()).select_from(Transaction).where(*conditions))
    query = _ordered(select(Transaction).where(*conditions))
    query = query.offset((filters.page - 1) * filters.limit).limit(filters.limit)
    return list(database.scalars(query)), total or 0


def export_transactions(
    database: Session, org_id: UUID, filters: TransactionFilters, maximum: int,
) -> list:
    query = select(Transaction, Category.name).outerjoin(
        Category, (Category.org_id == Transaction.org_id) & (Category.id == Transaction.category_id),
    ).where(*_conditions(org_id, filters))
    return list(database.execute(_ordered(query).limit(maximum + 1)))
