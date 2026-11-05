from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.modules.categories.models import Category

DEFAULT_CATEGORIES = (
    ("Sales", "income"),
    ("Other income", "income"),
    ("Office supplies", "expense"),
    ("Rent", "expense"),
    ("Utilities", "expense"),
    ("Other expenses", "expense"),
)


def seed_categories(database: Session, org_id: UUID) -> None:
    database.add_all(
        Category(org_id=org_id, name=name, type=kind) for name, kind in DEFAULT_CATEGORIES
    )


def get_category(
    database: Session, org_id: UUID, category_id: UUID, *, lock: bool = False,
) -> Category | None:
    query = select(Category).where(Category.org_id == org_id, Category.id == category_id)
    return database.scalar(query.with_for_update() if lock else query)


def list_categories(
    database: Session, org_id: UUID, kind: str | None, include_archived: bool,
) -> list[Category]:
    query = select(Category).where(Category.org_id == org_id)
    if kind is not None:
        query = query.where(Category.type == kind)
    if not include_archived:
        query = query.where(Category.archived_at.is_(None))
    return list(database.scalars(query.order_by(Category.type, Category.name, Category.id)))


def create_category(database: Session, org_id: UUID, name: str, kind: str) -> Category:
    category = Category(org_id=org_id, name=name, type=kind)
    database.add(category)
    database.flush()
    return category


def update_category(database: Session, org_id: UUID, category_id: UUID, changes: dict) -> Category:
    query = (
        update(Category)
        .where(Category.org_id == org_id, Category.id == category_id)
        .values(**changes)
        .returning(Category)
    )
    return database.scalars(query, execution_options={"populate_existing": True}).one()
