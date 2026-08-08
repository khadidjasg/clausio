# AI Processing Pipeline

This document describes exactly how a `Deposit` (raw client material) becomes
a `Specification` (structured, editable document), and how a user's
natural-language edit request is applied afterwards.

## Overview

```
Deposit created (pending)
        │
        ▼
Celery task: process_deposit_task  (apps/deposits/tasks.py)
        │
        ▼
core.services.pipeline.run_processing_pipeline(deposit_id)
        │
   ┌────┴────┐
   │ audio/   │  transcribe via TranscriptionClient
   │ video?   │  (deposit.status → transcribing → transcribed)
   └────┬────┘
        │ else: use deposit.raw_text directly (WhatsApp deposits)
        ▼
TextGenerationClient.generate_structured(prompt, schema_hint)
        │
        ▼
Specification created/updated (content = generated dict)
SpecRevision logged (origin = ai_generated)
Activity logged ("Specification generated" / "Specification regenerated")
```

## Triggering the Pipeline

The pipeline can be entered from three places, all converging on
`core.services.pipeline.launch_processing_pipeline(deposit_id)`, which simply
enqueues the Celery task (`process_deposit_task.delay(...)`):

1. **Manual upload** — `DepositViewSet.perform_create` in
   `apps/deposits/views.py`, after an audio/video file is uploaded via
   `POST /api/deposits/`.
2. **WhatsApp export import** — `DepositViewSet.import_whatsapp`, once per
   deposit created from a parsed `.zip` export (see
   [`docs/whatsapp-integration.md`](whatsapp-integration.md)).
3. **Live WhatsApp webhook** — `core.services.whatsapp_webhook.handle_incoming_whatsapp_event`,
   after successfully creating a deposit from an incoming Meta event.

## Step 1 — Transcription (audio/video only)

`run_processing_pipeline` (`core/services/pipeline.py`) sets
`Deposit.status = TRANSCRIBING`, then calls
`TranscriptionClient.transcribe(deposit.file.path)` using whichever client
`get_default_transcription_client()` returns (Groq by default — see below).
WhatsApp text deposits skip this step entirely: `deposit.transcript` is just
set to `deposit.raw_text`. Status moves to `TRANSCRIBED` once done.

## Step 2 — Structured Generation

The transcript is sent to `TextGenerationClient.generate_structured(prompt, schema_hint)`.
The prompt asks the model to draft a specification document from the
transcript; `schema_hint` is the empty `SpecDocument().to_dict()` shape
(from `core/domain/spec_sections.py`), telling the model exactly which
section keys to fill in. Both Groq and Gemini clients request the
provider's native JSON-mode output rather than parsing free text, to keep
the result reliably structured.

## Step 3 — Persistence

`_save_specification` (`core/services/pipeline.py`):

- `update_or_create`s the project's `Specification` with the generated
  content (a project has at most one `Specification`, `OneToOne`).
- Appends a `SpecRevision` snapshot with `origin=AI_GENERATED`.
- Logs an `Activity` entry — `"Specification generated"` for a first-time
  document, `"Specification regenerated"` if one already existed.

## AI Providers

Both providers implement the shared interface defined in
`core/infrastructure/ai_client.py`, so `core/services/pipeline.py` never
branches on which one is active.

### Groq (default)

- **Transcription**: Whisper `large-v3` via the Groq API.
- **Generation**: Llama 3.3 70B (`llama-3.3-70b-versatile`), called with
  `response_format={"type": "json_object"}` for structured JSON output.
- Two separate API calls (transcribe, then generate). Fast, with a generous
  free tier — see https://console.groq.com.

### Gemini

- **Both transcription and generation** are handled by a single class,
  `GeminiMultimodalClient`, using Gemini 2.0 Flash
  (`gemini-2.0-flash`). Gemini can accept the uploaded audio/video file
  directly (`genai.upload_file`) and generate content from it natively —
  no separate speech-to-text step required.
- Generation requests `generation_config={"response_mime_type": "application/json"}`
  for structured output.
- Free tier: https://aistudio.google.com.

Switching the default provider is a one-line change in
`get_default_transcription_client()` / `get_default_text_client()` — no
change required anywhere else in the codebase, by design.

## Retries

`process_deposit_task` (`apps/deposits/tasks.py`) is a Celery task with
`max_retries=3` and `default_retry_delay=30` seconds. Any exception raised
by `run_processing_pipeline` — a transient API error from Groq/Gemini,
a network timeout, etc. — triggers `self.retry(exc=exc)` rather than
silently failing the deposit.

## AI-Assisted Editing

Once a `Specification` exists, the user can refine it with a
natural-language instruction instead of manually rewriting sections:

`POST /api/specs/{id}/ask-ai/` → `SpecificationViewSet.ask_ai`
(`apps/specs/views.py`) → `core.services.spec_editor.apply_ai_edit`:

1. Sends the current `specification.content` plus the user's instruction to
   `TextGenerationClient.generate_structured`, asking for the **full**
   updated document in the same JSON structure (not a diff).
2. Overwrites `specification.content`, increments `specification.version`.
3. Appends a `SpecRevision` with `origin=AI_EDIT` and the instruction text
   preserved for history.
4. Logs an `Activity` entry ("AI improved document").

This reuses the same `TextGenerationClient` interface as the initial
generation step — no separate "editing model" or endpoint-specific AI logic
exists.

## Related Documentation

- [`docs/spec-document-structure.md`](spec-document-structure.md) — the
  fixed 7-section shape every generated document follows.
- [`docs/whatsapp-integration.md`](whatsapp-integration.md) — how deposits
  are created from WhatsApp sources specifically.
- [`docs/architecture.md`](architecture.md) — the layered architecture this
  pipeline lives in.
