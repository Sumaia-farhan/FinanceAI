from uuid import UUID

from sqlalchemy import func, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.modules.auth.models import Profile


def ensure_profile(database: Session, user_id: UUID) -> Profile:
    profile = database.get(Profile, user_id)
    if profile is not None:
        return profile
    database.execute(
        insert(Profile).values(id=user_id).on_conflict_do_nothing(index_elements=["id"])
    )
    return database.get_one(Profile, user_id)


def update_profile(database: Session, user_id: UUID, changes: dict) -> Profile:
    if not changes:
        return database.get_one(Profile, user_id)
    return database.scalars(
        update(Profile).where(Profile.id == user_id)
        .values(**changes, updated_at=func.now()).returning(Profile),
        execution_options={"populate_existing": True},
    ).one()
