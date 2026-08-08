# Technical Architecture

## Overview

The React frontend communicates exclusively with the Django API (REST, JSON,
served under `/api/`). The backend is organized into three layers to keep
business logic testable and independent of both Django and any single AI
provider:

- **`apps/`** (views) — receive HTTP requests, validate input via
  serializers, and delegate to a service. Views never contain business logic;
  their job is translating HTTP in and out.
- **`core/services/`** — orchestrate the actual work (e.g. `pipeline.py`
  chains transcription → specification generation). This is the layer views
  call into, and the layer Celery tasks call into.
- **`core/domain/`** — pure business rules and data structures (e.g. the
  fixed structure of a specification document in `spec_sections.py`), with
  zero dependency on Django. Fully unit-testable in isolation, no database
  required.
- **`core/infrastructure/`** — clients for external services (Groq, Gemini).
  A shared interface (`TranscriptionClient`, `TextGenerationClient` in
  `ai_client.py`) means the AI provider can be swapped — or A/B tested —
  without touching `core/services/` or any Django view.

Each Django app under `apps/` owns exactly one business domain (accounts,
clients, deposits, specs, editor, integrations, billing, activity, settings)
and is registered under its own URL prefix in `config/urls.py`.

## Request & Processing Flow

The pipeline that turns raw client material into a specification document
runs in four stages:

1. **Ingestion** — the user uploads a file (audio/video) or a WhatsApp
   export, or a message arrives live via the WhatsApp Business webhook
   (`apps/integrations/`).
2. **Deposit creation** — a `Deposit` row is created with status `pending`
   and, if applicable, the uploaded file is stored. (See
   [`docs/data-model.md`](data-model.md) for the full field list.)
3. **Asynchronous processing** — an async Celery task
   (`process_deposit_task`, `apps/deposits/tasks.py`) is enqueued so the
   HTTP request returns immediately without waiting on transcription or AI
   generation. The task calls `core/services/pipeline.py`, which:
   - transcribes the file if it's audio/video (via the configured
     `TranscriptionClient`), or uses the raw text directly for WhatsApp
     deposits;
   - sends the transcript to the configured `TextGenerationClient`, asking
     for a structured specification document matching the `SpecDocument`
     schema.
4. **Persistence & feedback** — the result is saved to `Specification`
   (JSONB content), a snapshot is appended to `SpecRevision` for history, an
   `Activity` entry is logged, and the frontend picks up the change via
   polling / React Query refetch.

See [`docs/ai-pipeline.md`](ai-pipeline.md) for the full detail of this flow,
including the Groq/Gemini provider interface and retry behavior.

## Why Celery + Redis Instead of Doing Everything in n8n

The core of the pipeline (AI orchestration, transcription) lives in
versioned, unit-tested Python code — `core/services/pipeline.py` and its
tests in `backend/tests/`. Celery + Redis give asynchronous execution with
retries (`max_retries=3` on `process_deposit_task`) without depending on an
external no-code tool for critical business logic.

n8n (`n8n/workflows/`) is intentionally kept for **optional, non-critical**
external integrations only — e.g. a Slack notification when a document is
generated, or a Notion export. If n8n is down or misconfigured, the core
product (uploading a deposit and getting a specification) keeps working.

## AI: Groq vs Gemini

Two AI clients implement the same interface
(`core/infrastructure/ai_client.py`), selected via
`get_default_transcription_client()` / `get_default_text_client()`:

- **Groq** (`GroqTranscriptionClient` + `GroqTextClient`) — a two-step
  pipeline: Whisper large-v3 for transcription, then Llama 3.3 70B
  (`llama-3.3-70b-versatile`) for structured generation (JSON mode). Fast,
  with a generous free tier. This is the **default** provider.
- **Gemini** (`GeminiMultimodalClient`) — Gemini 2.0 Flash can process
  audio/video natively in a single request (true multimodal input),
  implementing both `TranscriptionClient` and `TextGenerationClient` on the
  same class. Useful as a simpler, single-call alternative pipeline.

Because both implement the same abstract interface, `core/services/pipeline.py`
never needs to know which provider is active — swapping the default in
`ai_client.py` (or making it configurable per user/plan) requires no change
to the orchestration layer.

## Data Model Highlights

The full model reference lives in [`docs/data-model.md`](data-model.md).
Two design decisions worth calling out here:

- **JSONB for flexible content.** `Specification.content` and
  `ActiveDraft.sections` are stored as JSON rather than a fixed relational
  schema, because the shape of a generated document (number of sections,
  nested structure) is dictated by the AI provider's output and by frontend
  editor needs, not by a rigid backend schema.
- **No pagination envelope on list endpoints.** `REST_FRAMEWORK` in
  `config/settings/base.py` deliberately sets no global
  `DEFAULT_PAGINATION_CLASS`: the frontend expects raw JSON arrays
  (`/clients/`, `/projects/`, `/activity/`, `/billing/history/`, …). If an
  endpoint ever needs pagination for volume reasons, it must be set
  explicitly on that view and the matching frontend call updated to read
  `.results` — never enabled globally.

## Database

A single PostgreSQL database (via a local Docker container, or a managed
provider such as Supabase in production) serves several purposes at once:

- Standard relational data (users, clients, projects, deposits, billing
  records, activity log).
- JSONB fields for flexible content (specification sections, draft sections,
  workspace branding/security/integrations settings).
- The `pgvector` extension (via the `pgvector/pgvector:pg16` image), reserved
  for future vector search — e.g. comparing a new project's specification
  against historical ones. Not yet wired into any endpoint.

No separate NoSQL database is used: unnecessary at this scale, and it would
add deployment and consistency complexity for no real benefit.

## Free API Keys

- Groq: https://console.groq.com
- Gemini: https://aistudio.google.com
- WhatsApp Business API (Meta Cloud API): https://developers.facebook.com/docs/whatsapp/cloud-api
