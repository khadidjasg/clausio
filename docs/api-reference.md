# API Reference

This is a narrative, hand-maintained overview of the REST API. The
authoritative, always-current reference is generated automatically from the
code by `drf-spectacular` and served at:

- **Swagger UI**: `GET /api/docs`
- **Raw OpenAPI schema**: `GET /api/schema`

All endpoints below are mounted under the `/api/` prefix (see
`config/urls.py`). Unless stated otherwise, every endpoint requires a JWT
access token: `Authorization: Bearer <access_token>`.

## Authentication — `/api/auth/`

| Method & Path | Purpose |
|---|---|
| `POST /register/` | Create a local (email/password) account |
| `POST /login/` | Log in by email; returns a JWT pair. `rememberMe: true` extends the refresh token to 30 days (1 day otherwise) |
| `POST /refresh/` | Exchange a refresh token for a new access token |
| `GET/PUT/PATCH /me/` | Read or update the current user's profile |
| `DELETE /delete-account/` | Permanently delete the account and everything owned by it (cascades) |
| `POST /google/` | Exchange a Google ID token for a Clausio JWT pair (creates the account on first login) |
| `POST /github/` | Exchange a GitHub OAuth code for a Clausio JWT pair (creates the account on first login) |
| `POST /verify-email/` | Confirm the 6-digit email verification code |
| `POST /resend-verification/` | Resend the verification code |
| `POST /forgot-password/` | Request a password-reset code by email |
| `POST /reset-password/` | Reset the password using the code |
| `POST /change-password/` | Change password while authenticated |
| `POST /change-email/` | Request an email change (sends a code to the new address) |
| `POST /confirm-email-change/` | Confirm the email change with the code |

See [`docs/authentication.md`](authentication.md) for the full flow
(verification, OAuth account linking rules, token lifetimes).

## Clients & Projects — `/api/clients/`

Router-based (`DefaultRouter`), so each resource gets the standard
list/retrieve/create/update/partial_update/destroy set.

| Method & Path | Purpose |
|---|---|
| `GET/POST /clients/` | List / create clients owned by the current user |
| `GET/PUT/PATCH/DELETE /clients/{id}/` | Retrieve / update / delete a client |
| `DELETE /clients/delete-all/` | Bulk-delete all of the current user's clients |
| `GET/POST /clients/projects/` | List / create projects |
| `GET/PUT/PATCH/DELETE /clients/projects/{id}/` | Retrieve / update / delete a project |
| `DELETE /clients/projects/delete-all/` | Bulk-delete all of the current user's projects |

Project creation enforces the active plan's monthly project quota
(`ClientViewSet._enforce_project_limit`) — see
[`docs/whatsapp-integration.md`](whatsapp-integration.md#plan-gating) for how
plan gating works generally.

## Deposits — `/api/deposits/`

| Method & Path | Purpose |
|---|---|
| `GET/POST /` | List deposits, or upload an audio/video file for a project (triggers the async processing pipeline) |
| `GET/PUT/PATCH/DELETE /{id}/` | Retrieve / update / delete a deposit |
| `POST /import-whatsapp/` | Bulk-import a WhatsApp chat export (`.zip`, multipart: `project`, `file`). Splits it into one text deposit plus one deposit per supported media attachment, each queued into the pipeline |

## Specifications — `/api/specs/`

Read-only outside of the AI-edit action — specifications are only ever
produced by the processing pipeline, never created or deleted directly via
the API.

| Method & Path | Purpose |
|---|---|
| `GET /` | List specification documents |
| `GET /{id}/` | Retrieve a specification document |
| `POST /{id}/ask-ai/` | Apply a natural-language instruction (e.g. "make the timeline section more formal") to the document via the AI editing service; returns the updated specification |

## Editor — `/api/editor/`

Manages the user's single active scratch document (independent of any
saved `Specification`).

| Method & Path | Purpose |
|---|---|
| `GET/PUT/PATCH/DELETE /active/` | Read / save (full or partial) / delete the active draft. `GET` returns `null` for a brand-new account |
| `PUT /active/sections/` | Replace the full list of sections |
| `POST /active/sections/` | Append one section (an `id` is auto-generated if omitted) |
| `DELETE /active/sections/{section_id}/` | Remove a section (idempotent — returns 204 even if it doesn't exist) |
| `POST /active/upload-image/` | Upload an inline image (PNG/JPEG/GIF/WebP/SVG, max 8 MB) for embedding in the draft's rich-text content |

## Integrations — `/api/integrations/`

| Method & Path | Purpose |
|---|---|
| `GET /whatsapp/webhook/` | Subscription verification, called once by Meta when configuring the webhook. Not for manual use |
| `POST /whatsapp/webhook/` | Entry point for incoming WhatsApp messages. Authenticated via the `X-Hub-Signature-256` HMAC header (not a bearer token). Always returns 200, even on internal failures, to avoid triggering Meta's retry/disablement logic |

Full detail in [`docs/whatsapp-integration.md`](whatsapp-integration.md).

## Billing — `/api/billing/`

Stub implementation — no real payment processor. See
`apps/billing/plans.py` for the plan catalog (Starter / Pro / Business).

| Method & Path | Purpose |
|---|---|
| `GET /plans/` | List all available plans and their limits/features |
| `GET /subscription/` | Get the current user's subscription (auto-created as `starter` on first access; expiry auto-applied) |
| `POST /subscribe/` | Subscribe to a plan |
| `POST /subscription/cancel/` | Cancel the current subscription |
| `POST /subscription/renew/` | Renew the current subscription |
| `GET /history/` | List the user's billing history records |

## Activity — `/api/activity/`

Read-only.

| Method & Path | Purpose |
|---|---|
| `GET /` | List the current user's activity feed (most recent first, capped at 15 entries server-side) |
| `GET /{id}/` | Retrieve a single activity entry |

## Settings — `/api/settings/`

| Method & Path | Purpose |
|---|---|
| `GET/PUT/PATCH /preferences/` | Read/update per-user preferences (auto-created on first access) |
| `GET/PUT/PATCH /workspace/` | Read/update workspace settings (branding, security, integrations) |
| `GET /system/` | Read the single, app-wide system settings row (feature flags, maintenance mode) |
| `POST /reset/` | Reset preferences and workspace settings to defaults |
| `POST /import/` | Import a settings bundle (preferences + workspace settings) |

## Rate Limiting

Defined in `REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]`
(`config/settings/base.py`):

| Scope | Rate | Applies to |
|---|---|---|
| `auth` | 10/min per IP | Registration, login, OAuth endpoints (unauthenticated, so IP-based) |
| `whatsapp_webhook` | 60/min | The WhatsApp webhook endpoint — generous enough for Meta's normal message bursts, still bounded against abuse |

## Errors & Conventions

- Authentication failures return `401` with `{"detail": "...", "code": "..."}`.
  Notable codes: `no_active_account`, `email_not_verified`,
  `email_already_registered`.
- Plan-limit violations return `403` with a `code` field (e.g.
  `project_limit_reached`) so the frontend can show an upgrade prompt rather
  than a generic error.
- List endpoints return **raw JSON arrays**, not a paginated envelope — see
  [`docs/architecture.md`](architecture.md#data-model-highlights).
