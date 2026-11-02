# REST API

Base path is `/api/v1`. Current endpoint:

| Method | Path | Response |
| --- | --- | --- |
| GET | `/api/v1/health` | Public liveness. Returns HTTP 200 and `{"status":"ok"}`. |

FastAPI exposes Swagger UI at `/docs` and the schema at `/openapi.json`. As finance endpoints are added, organization-scoped routes will live under `/api/v1/organizations/{orgId}` and require a verified Supabase bearer token and current membership. API amounts are decimal strings and business dates use ISO calendar dates.
