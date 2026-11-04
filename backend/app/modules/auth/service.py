from sqlalchemy.orm import Session

from app.modules.auth import repository
from app.modules.auth.schemas import Account, ProfileUpdate, ProfileView
from app.modules.auth.security import Identity
from app.modules.organizations.service import list_workspaces


def get_account(database: Session, identity: Identity) -> Account:
    with database.begin():
        profile = repository.ensure_profile(database, identity.user_id)
        workspaces = list_workspaces(database, identity.user_id)
        return Account(email=identity.email, profile=ProfileView.model_validate(profile),
                       organizations=workspaces)


def edit_profile(database: Session, identity: Identity, payload: ProfileUpdate) -> ProfileView:
    with database.begin():
        repository.ensure_profile(database, identity.user_id)
        profile = repository.update_profile(
            database, identity.user_id, payload.model_dump(mode="json", exclude_unset=True)
        )
        return ProfileView.model_validate(profile)
