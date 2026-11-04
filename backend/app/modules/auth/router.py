from fastapi import APIRouter

from app.api.responses import Response
from app.database.session import Database
from app.modules.auth import service
from app.modules.auth.schemas import Account, ProfileUpdate, ProfileView
from app.modules.auth.security import CurrentIdentity

router = APIRouter(tags=["account"])


@router.get("/me")
def get_me(identity: CurrentIdentity, database: Database) -> Response[Account]:
    return Response(data=service.get_account(database, identity))


@router.patch("/me")
def update_me(
    payload: ProfileUpdate, identity: CurrentIdentity, database: Database,
) -> Response[ProfileView]:
    return Response(data=service.edit_profile(database, identity, payload))
