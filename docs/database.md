# Database design

PostgreSQL uses a separate `finance` schema and restricted runtime grants. Alembic will manage migrations with separate credentials. Supabase Auth owns user identities. The first migration will introduce profiles, organizations, and memberships.

Tenant-owned records carry `org_id`. Use composite foreign keys for tenant-owned relationships and recheck membership for worker jobs. Store money as `numeric(18,2)` and serialize it as decimal strings. Persist posted invoice payments and linked income together. Use unique source and idempotency keys for receipt approvals and other repeatable writes.

Planned domains are identities and memberships, categories and transactions, budgets, invoices and payments, receipts, report snapshots, jobs, AI history and usage, and audit events.
