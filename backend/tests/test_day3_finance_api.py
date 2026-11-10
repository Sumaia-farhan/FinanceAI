"""Run with FINANCEAI_TEST_DATABASE_URL pointing to a migrated disposable PostgreSQL database."""

import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.database.session import open_session
from app.main import create_app
from app.modules.auth.security import Identity, require_identity


@pytest.fixture
def workspaces():
    url = os.getenv("FINANCEAI_TEST_DATABASE_URL")
    if not url:
        pytest.skip("A migrated disposable PostgreSQL database is required.")
    engine = create_engine(url)
    owner, viewer = uuid4(), uuid4()
    app = create_app()
    app.dependency_overrides[require_identity] = lambda: Identity(owner, "owner@example.test")

    try:
        with engine.connect() as connection:
            with connection.begin() as transaction:
                connection.execute(text("INSERT INTO auth.users (id) VALUES (:id)"), [
                    {"id": owner}, {"id": viewer},
                ])

                def test_session():
                    with Session(bind=connection, join_transaction_mode="create_savepoint") as session:
                        yield session

                app.dependency_overrides[open_session] = test_session
                with TestClient(app) as client:
                    paths = []
                    for name in ("Workspace One", "Workspace Two"):
                        response = client.post("/api/v1/organizations", json={
                            "name": name, "timezone": "UTC", "opening_date": "2026-01-01",
                        })
                        assert response.status_code == 201, response.text
                        paths.append(f"/api/v1/organizations/{response.json()['data']['id']}")
                    connection.execute(
                        text("INSERT INTO finance.memberships (org_id, user_id, role) "
                             "VALUES (:org, :user_id, 'viewer')"),
                        {"org": paths[0].split("/")[-1], "user_id": viewer},
                    )
                    yield client, app, paths[0], paths[1], viewer
                transaction.rollback()
    finally:
        engine.dispose()


def _post_transaction(client, org, amount="0.10", **fields):
    return client.post(f"{org}/transactions", json={
        "type": "income", "amount": amount, "description": "Sale", "occurred_on": "2026-01-02", **fields,
    })


def test_crud_and_exact_amounts(workspaces):
    client, _, org, _, _ = workspaces
    category = client.post(f"{org}/categories", json={"name": "Consulting", "type": "income"})
    assert category.status_code == 201
    category_id = category.json()["data"]["id"]
    assert client.get(f"{org}/categories/{category_id}").status_code == 200
    assert client.patch(f"{org}/categories/{category_id}", json={"name": "Consulting revenue"}).status_code == 200

    first = _post_transaction(client, org, category_id=category_id)
    second = _post_transaction(client, org, "9999999999999999.99")
    assert first.status_code == second.status_code == 201
    assert first.json()["data"]["amount"] == "0.10"
    assert second.json()["data"]["amount"] == "9999999999999999.99"
    for rejected in (0.10, "0.001", "0.00", "-1.00"):
        assert _post_transaction(client, org, rejected).status_code == 422
    assert _post_transaction(client, org, occurred_on="2025-12-31").status_code == 422

    first_path = f"{org}/transactions/{first.json()['data']['id']}"
    assert client.patch(first_path, json={"amount": "0.20"}).status_code == 200
    assert client.get(first_path).json()["data"]["amount"] == "0.20"
    archived = client.patch(f"{org}/categories/{category_id}", json={"archived": True})
    assert archived.status_code == 200
    assert archived.json()["data"]["archived_at"]
    assert _post_transaction(client, org, category_id=category_id).status_code == 422

    voided = client.post(f"{first_path}/void", json={"reason": "Duplicate"})
    assert voided.status_code == 200
    assert voided.json()["data"]["status"] == "void"
    assert client.patch(first_path, json={"amount": "0.50"}).status_code == 409
    assert client.get(f"{org}/transactions").json()["meta"]["total"] == 1
    assert client.get(f"{org}/transactions", params={"status": "void"}).json()["meta"]["total"] == 1


def test_other_workspace_records_are_hidden_even_from_a_dual_member(workspaces):
    client, _, org, other, _ = workspaces
    categories = client.get(f"{other}/categories", params={"type": "income"}).json()["data"]
    other_category = categories[0]["id"]
    other_tx = _post_transaction(client, other, category_id=other_category).json()["data"]["id"]

    assert _post_transaction(client, org, category_id=other_category).status_code == 404
    assert client.get(f"{org}/transactions/{other_tx}").status_code == 404
    assert client.patch(f"{org}/transactions/{other_tx}", json={"amount": "1.00"}).status_code == 404
    assert client.post(f"{org}/transactions/{other_tx}/void", json={"reason": "Wrong org"}).status_code == 404
    assert client.patch(f"{org}/categories/{other_category}", json={"archived": True}).status_code == 404
    assert client.get(f"{org}/transactions").json()["data"] == []


def test_viewer_permissions_and_membership_scope(workspaces):
    client, app, org, other, viewer = workspaces
    app.dependency_overrides[require_identity] = lambda: Identity(viewer, "viewer@example.test")
    assert client.get(f"{org}/transactions").status_code == 200
    assert _post_transaction(client, org).status_code == 403
    assert client.post(f"{org}/categories", json={"name": "Other", "type": "income"}).status_code == 403
    assert client.get(f"{other}/categories").status_code == 404
    assert _post_transaction(client, other).status_code == 404


def test_retried_create_returns_one_record(workspaces):
    client, _, org, _, _ = workspaces
    payload = {"type": "income", "amount": "0.1", "description": "Sale", "occurred_on": "2026-01-02"}
    headers = {"Idempotency-Key": "txn-001"}
    route = f"{org}/transactions"
    first = client.post(route, headers=headers, json=payload)
    second = client.post(route, headers=headers, json={**payload, "amount": "0.10"})
    assert first.status_code == second.status_code == 201
    assert first.json()["data"]["id"] == second.json()["data"]["id"]
    assert client.post(route, headers=headers, json={**payload, "amount": "0.20"}).status_code == 409
    assert client.get(route).json()["meta"]["total"] == 1


def test_dashboard_date_range_and_membership(workspaces):
    client, app, org, other, viewer = workspaces
    assert _post_transaction(client, org, "0.10", occurred_on="2026-01-01").status_code == 201
    assert _post_transaction(client, org, "0.20", occurred_on="2026-01-02").status_code == 201
    assert _post_transaction(client, other, "100.00").status_code == 201
    response = client.get(f"{org}/analytics/dashboard", params={"from": "2026-01-02", "to": "2026-01-02"})
    assert response.status_code == 200, response.text
    summary = response.json()["data"]["summary"]
    assert summary["income"] == "0.20"
    assert summary["closing_cash"] == "0.30"
    invalid_range = client.get(
        f"{org}/analytics/dashboard", params={"from": "2026-02-01", "to": "2026-01-01"},
    )
    assert invalid_range.status_code == 422
    app.dependency_overrides[require_identity] = lambda: Identity(viewer, "viewer@example.test")
    assert client.get(f"{org}/analytics/dashboard").status_code == 200
    assert client.get(f"{other}/analytics/dashboard").status_code == 404


def test_csv_search_exports_all_matching_rows_within_workspace(workspaces):
    client, _, org, other, _ = workspaces
    assert _post_transaction(client, org, "0.10", description="Filtered sale").status_code == 201
    assert _post_transaction(client, other, "0.20", description="Filtered sale").status_code == 201
    assert _post_transaction(client, org, "0.30", description="Unrelated").status_code == 201
    response = client.get(f"{org}/transactions/export", params={"q": "Filtered", "page": 2})
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert response.text.count("Filtered sale") == 1
    assert '"0.10"' in response.text
    assert '"0.20"' not in response.text


def test_monthly_budget_crud_and_role_checks(workspaces):
    client, app, org, other, viewer = workspaces
    category = client.get(f"{org}/categories", params={"type": "expense"}).json()["data"][0]
    payload = {"category_id": category["id"], "month": "2026-01-01", "limit_amount": "10.00"}
    created = client.post(f"{org}/budgets", json=payload)
    assert created.status_code == 201, created.text
    assert client.post(f"{org}/budgets", json=payload).status_code == 409
    assert client.post(f"{other}/budgets", json=payload).status_code == 404
    assert client.post(f"{org}/transactions", json={
        "type": "expense", "amount": "8.00", "occurred_on": "2026-01-02",
        "category_id": category["id"], "description": "Seeded expense",
    }).status_code == 201
    row = client.get(f"{org}/budgets", params={"month": "2026-01-01"}).json()["data"][0]
    assert (row["spent"], row["remaining"], row["threshold"]) == ("8.00", "2.00", "warning")
    budget_path = f"{org}/budgets/{row['id']}"
    edited = client.patch(budget_path, json={"limit_amount": "8.00"})
    assert edited.json()["data"]["threshold"] == "reached"
    owner_dependency = app.dependency_overrides[require_identity]
    app.dependency_overrides[require_identity] = lambda: Identity(viewer, "viewer@example.test")
    assert client.delete(budget_path).status_code == 403
    app.dependency_overrides[require_identity] = owner_dependency
    assert client.delete(budget_path).status_code == 204
    assert client.get(f"{org}/budgets", params={"month": "2026-01-01"}).json()["data"] == []


def test_invoice_workflow_and_tenant_scope(workspaces):
    client, app, org, other, viewer = workspaces
    invoices = f"{org}/invoices"
    payload = {
        "customer_name": "Sample Business", "due_on": "2099-01-01",
        "items": [
            {"description": "First", "quantity": "0.005", "unit_price": "1.00"},
            {"description": "Second", "quantity": "0.005", "unit_price": "1.00"},
        ],
    }
    assert client.post(invoices, json={**payload, "items": []}).status_code == 422
    invalid_item = {"description": "Example", "quantity": "0.0001", "unit_price": "1.00"}
    assert client.post(invoices, json={**payload, "items": [invalid_item]}).status_code == 422
    headers = {"Idempotency-Key": "invoice-day6"}
    draft = client.post(invoices, json=payload, headers=headers)
    assert draft.status_code == 201, draft.text
    created = draft.json()["data"]
    invoice_id = created["id"]
    assert (created["status"], created["total"]) == ("draft", "0.02")
    retry = client.post(invoices, json=payload, headers=headers)
    assert retry.json()["data"]["id"] == invoice_id

    path = f"{invoices}/{invoice_id}"
    assert client.get(f"{other}/invoices/{invoice_id}").status_code == 404
    assert client.post(f"{other}/invoices/{invoice_id}/issue").status_code == 404
    assert client.patch(path, json={"due_on": "2000-01-01"}).status_code == 200
    assert client.post(f"{path}/issue").status_code == 422
    edited = client.patch(path, json={"due_on": "2099-01-01", "items": payload["items"][:1]})
    assert edited.json()["data"]["total"] == "0.01"
    issued = client.post(f"{path}/issue")
    assert issued.status_code == 200, issued.text
    snapshot = issued.json()["data"]
    assert (snapshot["status"], snapshot["total"], snapshot["outstanding"]) == ("issued", "0.01", "0.01")
    assert client.post(f"{path}/issue").json()["data"]["issued_on"] == snapshot["issued_on"]
    assert client.patch(path, json={"customer_name": "Changed"}).status_code == 409
    assert client.get(f"{org}/transactions").json()["meta"]["total"] == 0

    app.dependency_overrides[require_identity] = lambda: Identity(viewer, "viewer@example.test")
    assert client.get(path).status_code == 200
    assert client.post(invoices, json=payload).status_code == 403
    assert client.post(f"{path}/issue").status_code == 403
