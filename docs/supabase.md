# Hosted Supabase configuration

## Auth and application settings

1. Use a hosted Supabase project with email/password authentication and email confirmation enabled. Set its site URL to the frontend origin and add the exact `/auth/confirm` URL to the redirect allowlist.
2. In the **Confirm signup** email template, set the link to `{{ .SiteURL }}/auth/confirm?token_hash={{ .TokenHash }}&type=email`. In the **Reset password** template, use `{{ .SiteURL }}/auth/confirm?token_hash={{ .TokenHash }}&type=recovery`. Use a separate Supabase project or matching site URL for each frontend environment.
3. Set the frontend `APP_URL`, `NEXT_PUBLIC_API_BASE_URL`, `NEXT_PUBLIC_SUPABASE_URL`, and `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`. Use that same Supabase project URL and publishable key in the API. Only privileged database credentials and future storage/provider secrets belong exclusively in the API environment.

## PostgreSQL

Create a dedicated login role named `financeai_app` with a securely generated password and no elevated privileges. Configure its `postgresql+psycopg` connection string as `DATABASE_URL`. Set `MIGRATION_DATABASE_URL` to a separate migration connection with permission to create the schema, reference `auth.users` and grant privileges to `financeai_app`. Apply the Alembic revisions from `backend/` once the hosted environment and its dependencies are available. Keep `finance` out of the hosted project's exposed Data API schemas.

## Runtime acceptance

Verify sign-up, confirmation, sign-in, reset and sign-out with a test email. Complete the profile, then create a workspace and check that its owner membership and categories were committed. Confirm that a second account cannot open the first account's workspace and that protected APIs reject an expired or malformed bearer token.
