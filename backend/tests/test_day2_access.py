from uuid import uuid4

import httpx
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.database.session import open_session
from app.main import create_app
from app.modules.auth.security import Identity, require_identity
from app.modules.organizations import repository


def test_missing_token_is_unauthorized():
    with TestClient(create_app()) as client:
        response = client.get("/api/v1/me")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_supabase_rejected_token_is_unauthorized():
    app = create_app(Settings(
        supabase_url="https://example.invalid", supabase_publishable_key="test",
    ))
    with TestClient(app) as browser, httpx.Client(transport=httpx.MockTransport(
        lambda request: httpx.Response(401),
    )) as auth:
        app.state.auth_client = auth
        response = browser.get("/api/v1/me", headers={"Authorization": "Bearer bad-token"})
    assert response.status_code == 401


def test_workspace_outside_current_memberships_is_hidden(monkeypatch):
    app = create_app()
    app.dependency_overrides[require_identity] = lambda: Identity(uuid4(), "test@example.net")
    app.dependency_overrides[open_session] = lambda: object()
    monkeypatch.setattr(repository, "find_membership", lambda *_: None)
    with TestClient(app) as browser:
        response = browser.get(f"/api/v1/organizations/{uuid4()}")
    assert response.status_code == 404
