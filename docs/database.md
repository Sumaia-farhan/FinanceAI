# Database design

The first Alembic migration creates the private `finance` schema with profiles, organizations, memberships and categories. Supabase Auth owns user identities. Each user has a single profile backed by their Auth UUID. Memberships are unique per organization and user. Workspace creation commits the organization, its owner membership, and initial categories together.

The migration requires a pre-created `financeai_app` runtime role and grants only the table access required for Day 2. Keep `finance` outside Supabase's exposed API schemas. See [Supabase setup](supabase.md) for runtime and migration credentials.

Tenant-owned records carry `org_id`. Use composite foreign keys for tenant-owned relationships and recheck live membership for worker jobs. Money uses `numeric(18,2)` and decimal strings in the API. Later migrations add transactions, budgets, invoices and payments, receipts, report snapshots, jobs, AI history and usage, and audit events.

## Day 3 transaction migration

Revision `0002_transactions` adds the ledger and category runtime permissions. The category foreign key includes workspace, category ID and type. A second composite foreign key ties each row's currency to its workspace. Void metadata preserves who voided the record, when, and why. The runtime role has no transaction delete privilege.

Repository checks apply and roll back the revisions on PostgreSQL using runner-provided tools. They verify exact addition, foreign-key checks, void totals and database grants. FastAPI CRUD and tenant-access tests require an already migrated disposable PostgreSQL database. With application dependencies available in that environment, set `FINANCEAI_TEST_DATABASE_URL` to a fixture connection that can seed `auth.users`, then run `python -m pytest tests/test_day3_finance_api.py` from `backend/`.

## Invoice migration

Revision `0004_invoices` adds invoice drafts, line items, and a counter scoped to each workspace. Composite foreign keys protect the currency and tenant boundary. PostgreSQL generates cent-rounded line totals and checks the saved invoice total at issuance. Triggers freeze issued snapshots and prevent changes to their lines. The API and the line trigger lock the parent invoice before mutating it, so an edit and an issue cannot commit conflicting changes.
