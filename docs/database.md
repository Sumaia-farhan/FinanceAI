# Database design

The first Alembic migration creates the private `finance` schema with profiles, organizations, memberships and categories. Supabase Auth owns user identities. Each user has a single profile backed by their Auth UUID. Memberships are unique per organization and user. Workspace creation commits the organization, its owner membership, and initial categories together.

The migration requires a pre-created `financeai_app` runtime role and grants only the table access required for Day 2. Keep `finance` outside Supabase's exposed API schemas. See [Supabase setup](supabase.md) for runtime and migration credentials.

Tenant-owned records carry `org_id`. Use composite foreign keys for tenant-owned relationships and recheck live membership for worker jobs. Money uses `numeric(18,2)` and decimal strings in the API. Later migrations add transactions, budgets, invoices and payments, receipts, report snapshots, jobs, AI history and usage, and audit events.
