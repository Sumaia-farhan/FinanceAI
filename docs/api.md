# REST API

The base path is `/api/v1`. FastAPI exposes Swagger UI at `/docs` and the schema at `/openapi.json`.

| Method | Path | Behavior |
| --- | --- | --- |
| GET | `/health` | Public liveness, `{"status":"ok"}`. |
| GET | `/me` | Verified email, profile and workspaces for the current user. |
| PATCH | `/me` | Update profile name or avatar URL. An explicit null clears the avatar. |
| GET | `/organizations` | List workspaces the caller belongs to. |
| POST | `/organizations` | Create a workspace, owner membership and starter categories atomically. Returns 201. |
| GET | `/organizations/{orgId}` | Read the workspace with any current membership. |
| PATCH | `/organizations/{orgId}` | Owners may edit name, timezone, AI consent and quota. |

Identity and organization routes require a Supabase access token in the bearer authorization header. The API verifies it against the configured project and looks up memberships in PostgreSQL. Missing or invalid credentials return 401. Workspace IDs outside the caller's membership return 404. A workspace member without the required role receives 403.

Success responses for these routes wrap the result in `data` alongside a `request_id`. Create requests use an IANA timezone, an ISO currency with two decimal places, a decimal-string opening balance, and an ISO opening date. Read responses serialize money as a decimal string.
