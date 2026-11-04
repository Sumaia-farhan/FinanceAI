from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

import httpx
import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class Identity:
    user_id: UUID
    email: str


def unauthorized() -> HTTPException:
    return HTTPException(
        401, "A valid Supabase access token is required.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def require_identity(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> Identity:
    if credentials is None or len(credentials.credentials) > 8192:
        raise unauthorized()
    settings = request.app.state.settings
    if not settings.supabase_url or not settings.supabase_publishable_key:
        raise HTTPException(503, "Authentication is unavailable.")

    token = credentials.credentials
    auth_url = settings.supabase_url.rstrip("/") + "/auth/v1"
    try:
        response = request.app.state.auth_client.get(
            auth_url + "/user",
            headers={"apikey": settings.supabase_publishable_key, "Authorization": f"Bearer {token}"},
        )
    except httpx.RequestError as error:
        raise HTTPException(503, "Authentication is temporarily unavailable.") from error

    if response.status_code in (400, 401, 403):
        raise unauthorized()
    if response.status_code != 200:
        raise HTTPException(503, "Authentication is temporarily unavailable.")

    # The project's Auth server has already verified this exact token's signature.
    # Check this API's claim requirements and bind the subject to the verified user.
    try:
        claims = jwt.decode(
            token,
            options={
                "verify_signature": False,
                "verify_aud": True,
                "verify_iss": True,
                "verify_exp": True,
                "require": ["iss", "aud", "exp", "sub"],
            },
            issuer=settings.supabase_jwt_issuer or auth_url,
            audience=settings.supabase_jwt_audience,
        )
        user = response.json()
        subject = UUID(claims["sub"])
        email = user["email"]
        if (
            claims.get("role") != "authenticated"
            or subject != UUID(user["id"])
            or not isinstance(email, str)
            or not email
            or not user.get("email_confirmed_at")
        ):
            raise unauthorized()
    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError, AttributeError) as error:
        raise unauthorized() from error

    return Identity(subject, email)


CurrentIdentity = Annotated[Identity, Depends(require_identity)]
