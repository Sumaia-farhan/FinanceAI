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

## Categories and transactions

These routes are relative to `/organizations/{orgId}`. Owners, members and viewers may read. Owners and members may write.

| Method | Path | Behavior |
| --- | --- | --- |
| GET | `/categories` | List categories, with optional `type` and `include_archived`. |
| POST | `/categories` | Create an income or expense category. |
| GET | `/categories/{id}` | Read a category in the current workspace. |
| PATCH | `/categories/{id}` | Rename or set `archived` to true or false. |
| GET | `/transactions` | List transactions with pagination and filters. |
| POST | `/transactions` | Record a manual income or expense transaction. Returns 201. |
| GET | `/transactions/{id}` | Read a transaction in the current workspace. |
| PATCH | `/transactions/{id}` | Edit a posted manual transaction. |
| POST | `/transactions/{id}/void` | Void a manual transaction with a required `reason`. |

Transaction amounts use decimal strings such as `"12.30"`. Positive values may have up to 16 whole digits and two fractional digits. The workspace sets the transaction currency. Transactions dated before the workspace opening date are rejected. A transaction can reference an active category of the same type within that workspace.

List filters include inclusive `from` and `to` dates, `type`, `category_id`, a description or merchant search via `q`, and `status` (`posted`, `void`, or `all`). By default only posted rows appear. Use `page` and `limit` to page through results. The response includes `meta` with the page, limit, and total.

Send an `Idempotency-Key` when creating a transaction that may be retried. The same user and workspace can replay the same normalized data with that key and receive the original record. Using the same key with different data returns 409.

## Dashboard analytics

These read endpoints are relative to `/organizations/{orgId}` and require workspace membership.

| Path | Result |
| --- | --- |
| `/analytics/dashboard` | Summary, monthly trends and expense categories from the same database statement. |
| `/analytics/summary` | Income, expenses, net cash flow and closing cash. |
| `/analytics/trends` | Ordered `period_start` buckets. Pass `group=day` or `group=month`. |
| `/analytics/categories` | Sorted category totals. Pass `type=income` or `type=expense`. |

Pass inclusive ISO dates with `from` and `to` for up to 366 days. When both are omitted, the API uses the first day of the current month through today in the workspace timezone. Monthly buckets only count dates in the selected range. Months with no activity appear as zero. Archived categories remain visible in their historical totals.

All amounts are decimal strings in workspace currency. Net cash flow includes posted movements during the selected period. Closing cash includes the opening balance and posted movements from opening through the end date. Closing cash before the opening date is unavailable. Invoice outstanding reflects issued invoices through the selected end date, minus posted payments through that date.

## Transaction CSV and monthly budgets

`GET /transactions/export` applies the same workspace and filters as the transaction list. It exports all matching rows regardless of pagination, up to 10,000 rows. The attachment includes exact decimal amounts, category names, and transaction status. Text that resembles spreadsheet formulas receives a protective prefix in the quoted CSV field.

These budget routes are relative to `/organizations/{orgId}`. Members and owners can write. Viewers can read.

| Method | Path | Behavior |
| --- | --- | --- |
| GET | `/budgets?month=YYYY-MM-01` | List category limits and usage for the month. Defaults to the current workspace month. |
| POST | `/budgets` | Add a positive decimal-string limit for an active expense category and month. |
| PATCH | `/budgets/{id}` | Edit the amount and return recalculated usage. |
| DELETE | `/budgets/{id}` | Remove this limit. Returns 204. |

Usage includes posted expenses in the budget category between the first day and the last day of the month. Responses include spent, remaining, usage percentage, and threshold. `warning` starts at 80%, and `reached` starts at 100%. The threshold compares exact amounts before formatting.

## Invoice drafts and issuance

Routes are relative to `/organizations/{orgId}`. Viewers can read. Owners and members can create, edit, and issue.

| Method | Path | Behavior |
| --- | --- | --- |
| GET | `/invoices` | List with pagination, status, overdue, customer or number search, and optional inclusive due-date bounds. |
| POST | `/invoices` | Create a draft. Accepts `Idempotency-Key` for retries. |
| GET | `/invoices/{id}` | Read the invoice and its ordered line items. |
| PATCH | `/invoices/{id}` | Change draft customer details, due date, notes, or line items. Sending `items` replaces the list. |
| POST | `/invoices/{id}/issue` | Freeze a saved draft and set the issue date using the workspace timezone. Retrying a successful issue returns the same invoice. |

A draft needs a customer name, a due date, and one to 100 lines. A line contains a description, a positive quantity with up to three fractional digits, and a non-negative unit price with up to two fractional digits. Quantities and prices are strings. The API rounds each line half up to cents and sums the resulting line totals. The invoice uses the workspace currency and has no tax in this version. Issuance rejects past due dates and leaves cash flow untouched. Record a partial or full payment using `POST /invoices/{id}/payments` with a decimal-string `amount`, `paid_on`, optional `reference`, and `Idempotency-Key` header. Each posted payment creates one linked income entry. Overpayments are rejected. Use `POST /invoices/{id}/payments/{paymentId}/void` with a reason to void the linked income. `POST /invoices/{id}/void` requires a reason and no active payments.

## Private receipts and job preparation

These routes are relative to `/organizations/{orgId}`. `GET /receipts` lists the most recent 100 metadata records. Owners and members can upload a JPEG, PNG or WebP up to 5 MB using multipart field `image` on `POST /receipts`. The server decodes and re-encodes the image before storage and enqueues a preparation job. `GET /receipts/{id}/image` checks membership on every request and serves a private, non-cacheable preview. Owners and members may requeue a failed receipt with `POST /receipts/{id}/retry`.

Use a private Supabase bucket and the server-only storage credentials. Start the worker with `python -m app.workers.runner` in the configured backend environment. The worker rechecks membership, verifies the stored image, and uses a lease and bounded retries. Successful preparation puts the receipt in the review state. Model extraction and financial approval are later work.

## Financial report snapshots

Within a workspace, `GET /reports` lists saved snapshots, `POST /reports` creates one, `GET /reports/{id}` reads it, and `GET /reports/{id}/export` downloads the saved metrics and category breakdown as CSV. Generate a report with inclusive `from` and `to` dates and a `kind` of `custom` or `monthly`. Monthly reports cover a full calendar month. Creating a report requires an owner or member. The snapshot comes from the same cash-basis analytics used by the dashboard and remains fixed as ledger records change.

## Workspace access and AI consent

Owners create a one-time invitation using `POST /organizations/{orgId}/invitations` and can list or modify memberships at `/organizations/{orgId}/members`. A confirmed user accepts through `POST /invitations/accept` using the token for their verified email. `GET /organizations/{orgId}/audit` returns recent redacted events for owners.

`GET /organizations/{orgId}/ai/status` returns workspace opt-in, configured status, usage and quota. Owners manage consent and daily quota in Workspace Access. Set the OpenRouter key and the approved provider slugs on the API server. AI uses explicitly approved routes that support the requested parameters and meet the configured Zero Data Retention policy. Configure and verify the route before submitting real workspace records.

## Financial assistant

`POST /organizations/{orgId}/ai/chat` takes a message, optional conversation ID, and optional inclusive date bounds. It returns a private conversation ID, an answer and verified evidence. A maximum tool-step count and call count bound each request. The allowed tools return income, expenses, categories and cash metrics for the server-selected workspace and period. Conversation lists, history and archival are scoped to the signed-in owner of the thread.

## Expense suggestions, receipt approval and report narratives

The assistant can include verified budget usage as evidence. `POST /organizations/{orgId}/ai/categorize` suggests an active expense category for a workspace member. Suggestions leave financial records unchanged.

Receipt extraction queues through `POST /organizations/{orgId}/receipts/{id}/extract` using owner consent and the approved vision route. Members verify all fields before approval. `POST .../approve` records one linked expense, and repeated approval returns the same receipt and transaction. `POST .../reject` marks a receipt rejected. `GET .../preview` returns a short-lived signed link after checking membership. Manual review is available when model processing fails.

Members can request optional AI text for a saved report via `POST /organizations/{orgId}/reports/{id}/retry`. The narrative job receives selected metrics. Verified report values and CSV remain available if AI fails.
