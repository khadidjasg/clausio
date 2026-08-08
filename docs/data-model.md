# Data Model

This document lists every Django model in the backend, grouped by app, with
their purpose, key fields, and relationships. For the reasoning behind
JSONB usage and the no-pagination convention, see
[`docs/architecture.md`](architecture.md).

## `apps.accounts` — Users

### `User` (extends Django's `AbstractUser`)

The freelancer or agency member using Clausio.

| Field | Type | Notes |
|---|---|---|
| `email` | `EmailField` | Login identifier. Unique, case-insensitive (`UniqueConstraint` on `Lower(email)`) |
| `full_name` | `CharField` | |
| `company_name` | `CharField` | |
| `avatar` | `FileField` | Optional profile picture |
| `role` | `CharField` | Freelancer, Agency, Project Manager, etc. — collected during onboarding |
| `auth_provider` | `CharField` (choices) | `local`, `google`, or `github` |
| `email_verified` | `BooleanField` | |
| `email_verification_code` / `_expires_at` | | 6-digit code flow |
| `password_reset_code` / `_expires_at` | | 6-digit code flow |
| `pending_email` / `pending_email_code` / `_expires_at` | | Email-change confirmation flow — see [`docs/authentication.md`](authentication.md) |

One email maps to exactly one account, enforced at the database level. This
guarantee is relied on by the OAuth account-linking logic in
`apps/accounts/social_auth.py`.

## `apps.clients` — Clients & Projects

### `Client`

The freelancer's end client — the person or company they exchange with for a
given project.

| Field | Type | Notes |
|---|---|---|
| `owner` | FK → `User` | `CASCADE` |
| `name`, `email`, `company`, `address`, `website`, `notes` | | |
| `phone_number` | `CharField` | E.164 format (e.g. `+213612345678`), validated by regex; used to match incoming WhatsApp messages |

Constraint: `(owner, phone_number)` unique when `phone_number` is not empty
— two different clients of the same freelancer cannot share a phone number.

### `Project`

A project is a specification document to be produced for a given client.

| Field | Type | Notes |
|---|---|---|
| `owner` | FK → `User` | `CASCADE` |
| `client` | FK → `Client` | `CASCADE` |
| `name`, `description`, `budget`, `deadline`, `tags` | | |
| `status` | `CharField` (choices) | `Draft`, `Processing`, `Completed` |
| `source` | `CharField` (choices) | `WhatsApp`, `Meeting Audio`, `Video`, `Manual` |
| `progress` | `PositiveSmallIntegerField` | Derived automatically from `status` on every `save()` |

Progress mapping (`Project.PROGRESS_BY_STATUS`): `Draft` → 25%,
`Processing` → 70%, `Completed` → 100%. Draft is intentionally not 0%,
since creating a project (client assigned, name and source set) already
represents real progress. This mapping is duplicated in the historical data
migration `apps/clients/migrations/0004_recompute_project_progress.py`,
which must stay frozen — any future change to the mapping should ship as a
**new** data migration rather than editing the old one.

## `apps.deposits` — Raw Material

### `Deposit`

A deposit is a raw source to be processed into a specification document —
either a manual upload (audio/video/WhatsApp export) or an item created by
the live WhatsApp webhook.

| Field | Type | Notes |
|---|---|---|
| `project` | FK → `Project` | `CASCADE` |
| `source_type` | `CharField` (choices) | `audio`, `video`, `whatsapp_export` (fallback import), `whatsapp_live` (webhook) |
| `status` | `CharField` (choices) | `pending`, `transcribing`, `transcribed`, `failed` |
| `file` | `FileField` | Uploaded audio/video, stored under `deposits/%Y/%m/` |
| `raw_text` | `TextField` | Raw text for WhatsApp-type deposits |
| `transcript` | `TextField` | Filled in by the processing pipeline |

A `post_delete` signal (`apps/deposits/signals.py`) removes the associated
file from storage whenever a `Deposit` row is deleted — including when it's
deleted as part of a cascaded `Project.delete()` — since Django's `CASCADE`
only cleans up database rows, never the files a `FileField` points at.

## `apps.specs` — Generated Specifications

### `Specification`

The specification document generated for a project. One-to-one with
`Project`; content stored as JSONB for structural flexibility.

| Field | Type | Notes |
|---|---|---|
| `project` | `OneToOneField` → `Project` | `CASCADE` |
| `content` | `JSONField` | Structured sections — see [`docs/spec-document-structure.md`](spec-document-structure.md) |
| `version` | `PositiveIntegerField` | Incremented on every AI edit |

### `SpecRevision`

History of edits to a specification, manual or AI-driven.

| Field | Type | Notes |
|---|---|---|
| `specification` | FK → `Specification` | `CASCADE` |
| `origin` | `CharField` (choices) | `ai_generated`, `ai_edit`, `manual_edit` |
| `instruction` | `TextField` | The natural-language instruction sent to the AI, if applicable |
| `content_snapshot` | `JSONField` | Full document content at that point in time |

## `apps.editor` — Scratch Document

### `ActiveDraft`

The user's in-progress, not-yet-saved document in the rich-text editor. One
per user — not tied to a specific project, though it can optionally
reference one.

| Field | Type | Notes |
|---|---|---|
| `owner` | `OneToOneField` → `User` | `CASCADE` |
| `project` | FK → `Project`, nullable | `SET_NULL` — optional link set from the editor |
| `contract_id`, `title`, `client_name`, `project_name`, `language` | | |
| `source` | `CharField` (choices) | `ai-generated` or `manual` |
| `sections` | `JSONField` (list) | Each item may contain sanitized HTML (see `apps/editor/sanitize.py`) |

### `DraftImage`

An inline image uploaded from the editor, referenced by URL inside a
section's HTML content.

| Field | Type | Notes |
|---|---|---|
| `owner` | FK → `User` | `CASCADE` |
| `image` | `FileField` | Stored under `editor_images/%Y/%m/` |

## `apps.integrations` — WhatsApp Webhook Log

### `WhatsAppEvent`

Raw log of every event received from the Meta webhook, kept for debugging
and auditing regardless of whether it was successfully processed.

| Field | Type | Notes |
|---|---|---|
| `payload` | `JSONField` | The full raw payload received from Meta |
| `processed` | `BooleanField` | |
| `matched_client` | FK → `Client`, nullable | `SET_NULL` |
| `deposit` | FK → `Deposit`, nullable | `SET_NULL` — set once a deposit was successfully created |
| `error_reason` | `CharField` | Human-readable reason the event could not be fully processed |

## `apps.billing` — Plans & Subscriptions (Stub)

No real payment processor is integrated; these models exist so the frontend
has consistent state across reloads, with an API contract designed to stay
stable once a real provider (e.g. Stripe) is added. Plan definitions
themselves (`starter`, `pro`, `business`) live in code, in
`apps/billing/plans.py`, not in the database.

### `Subscription`

| Field | Type | Notes |
|---|---|---|
| `user` | `OneToOneField` → `User` | `CASCADE` |
| `plan_id` | `CharField` (choices) | One of `PLAN_IDS` from `plans.py` |
| `billing_cycle` | `CharField` (choices) | `monthly` or `yearly` |
| `status` | `CharField` (choices) | `active`, `cancelled`, `expired` |
| `auto_renew` | `BooleanField` | |
| `start_date`, `end_date` | `DateTimeField` | |

### `BillingRecord`

A line item in the user's billing history.

| Field | Type | Notes |
|---|---|---|
| `user` | FK → `User` | `CASCADE` |
| `amount`, `currency`, `plan`, `description` | | |
| `status` | `CharField` (choices) | `paid`, `pending`, `failed`, `refunded` |

## `apps.activity` — Activity Feed

### `Activity`

A single entry in a user's activity feed. Created server-side only (via
`apps/activity/services.py::log_activity`) whenever something notable
happens; the frontend reads this list (`GET /api/activity/`) but never
writes to it directly.

| Field | Type | Notes |
|---|---|---|
| `owner` | FK → `User` | `CASCADE` |
| `title`, `description` | | |
| `source` | `CharField` (choices) | `AI`, `Upload`, `Manual` — kept in sync with the frontend's `RecentActivity['source']` type |
| `project`, `client`, `specification` | FK, nullable | All `SET_NULL` — deleting the related object must not delete history |

Capped at 15 entries per user (`MAX_ACTIVITIES_PER_USER`); the oldest
entries are trimmed automatically after each write.

## `apps.settings` — Preferences & Configuration

### `UserPreferences`

Per-user preferences (Settings page, "Preferences" tab). One row per user,
created lazily on first access.

| Field | Type | Notes |
|---|---|---|
| `user` | `OneToOneField` → `User` | `CASCADE` |
| `auto_generate_spec`, `auto_save`, `notifications` | `BooleanField` | |
| `default_export_format` | `CharField` (choices) | `PDF`, `DOCX`, `Markdown` |
| `ai_output_language` | `CharField` (choices) | `English`, `Français`, `Arabic` |
| `theme` | `CharField` (choices) | `light`, `dark`, `system` |

### `WorkspaceSettings`

Per-user workspace configuration (branding, security, integrations).
Clausio is single-tenant per freelancer today, hence a `OneToOne` on `User`
rather than a separate "organization" model.

| Field | Type | Notes |
|---|---|---|
| `user` | `OneToOneField` → `User` | `CASCADE` |
| `auto_generate_spec`, `auto_save` | `BooleanField` | |
| `default_export_format`, `ai_output_language` | | Same choices as `UserPreferences` |
| `default_template` | `CharField` | |
| `branding`, `security`, `integrations` | `JSONField` | Kept as JSON to mirror the frontend's nested `WorkspaceSettings` shape exactly, avoiding a per-field migration every time these groups evolve |

### `SystemSettings`

A single, app-wide row describing platform status and feature flags.
Read-only from the API; edited by staff through `/admin/`.

| Field | Type | Notes |
|---|---|---|
| `maintenance_mode` | `BooleanField` | |
| `version` | `CharField` | |
| `feature_ai_generation`, `feature_document_editor`, `feature_team_collaboration`, `feature_analytics` | `BooleanField` | Feature flags |

Accessed via `SystemSettings.current()`, which `get_or_create`s the single
row with `pk=1`.

## Entity Relationship Summary

```
User ──< Client ──< Project ──< Deposit
  │         │           │
  │         │           ├──1:1── Specification ──< SpecRevision
  │         │           │
  │         │           └──0:N── ActiveDraft (optional link)
  │         │
  │         └──< WhatsAppEvent (matched_client)
  │
  ├──1:1── Subscription
  ├──< BillingRecord
  ├──< Activity  (project / client / specification optionally linked)
  ├──1:1── UserPreferences
  ├──1:1── WorkspaceSettings
  ├──1:1── ActiveDraft
  └──< DraftImage
```
