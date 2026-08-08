# WhatsApp Integration

Clausio can pull client conversations from WhatsApp in two different ways,
covering both a live, real-time integration and a zero-setup fallback:

1. **Chat export import** — the user exports a conversation from the
   WhatsApp app ("Export chat") and uploads the resulting `.zip`. Works for
   every user, on every plan, with no Meta configuration required.
2. **Live webhook** — messages sent by a client on WhatsApp are received by
   Clausio in real time via the Meta WhatsApp Business Cloud API. Requires a
   configured Meta developer app and is gated to the Pro/Business plans.

Both paths converge on the same result: one or more `Deposit` rows queued
into the [AI processing pipeline](ai-pipeline.md).

## 1. Chat Export Import

Endpoint: `POST /api/deposits/import-whatsapp/` (multipart:
`project`, `file`) — see `DepositViewSet.import_whatsapp` in
`apps/deposits/views.py`.

Parsing logic lives in `core/services/whatsapp_export_parser.py` and
handles both export formats WhatsApp produces:

- **Android**: `12/01/2026, 09:15 - Alice: message`
- **iOS**: `[12/01/2026, 09:15:32] Alice: message`

Steps:

1. The uploaded `.zip` is opened and its single `.txt` transcript file is
   located and parsed line by line (`parse_chat_text`). Lines without a
   timestamp are treated as continuations of the previous message
   (multi-line messages).
2. Each parsed message is classified:
   - **Plain text** → collected into `text_messages`.
   - **Attachment reference** (`<attached: IMG.jpg>` or
     `IMG.jpg (file attached)`) → the parser looks up the real file inside
     the archive (exact name match, then suffix match to tolerate path
     variations) and classifies its extension:
     - **Audio** (`.opus`, `.mp3`, `.m4a`, `.ogg`, `.aac`, `.flac`) or
       **video** (`.mp4`, `.mov`, `.webm`, `.mkv`) → `media_messages`,
       eligible for the AI pipeline.
     - Anything else (images, PDFs, …) → `skipped_attachments`, reported to
       the user but not processed (the pipeline only transcribes audio/video).
   - Referenced but missing from the archive → `missing_attachments`.
3. `import_whatsapp` then creates:
   - **One** `Deposit` (`source_type=whatsapp_export`) merging **all** text
     messages into a single chronological transcript, if any text messages
     were found.
   - **One `Deposit` per media attachment** (`source_type=audio` or
     `video`), with the actual file bytes extracted from the archive.
4. Every created deposit is immediately queued into the processing pipeline
   (`launch_processing_pipeline`).
5. The response reports counts and any skipped/missing attachments so the
   frontend can inform the user of anything that couldn't be processed.

Ownership is checked before the project ID is used
(`Project.objects.filter(id=project_id, owner=request.user)`) to prevent an
IDOR vulnerability (importing into a project you don't own).

## 2. Live Webhook (Meta Cloud API)

Endpoint: `apps/integrations/views.py::WhatsAppWebhookView`, mounted at
`/api/integrations/whatsapp/webhook/`.

### Subscription Verification (`GET`)

Called once by Meta when the webhook URL is configured in the developer
dashboard. Echoes back `hub.challenge` if `hub.mode == "subscribe"` and
`hub.verify_token` matches `WHATSAPP_VERIFY_TOKEN`; otherwise returns `403`.

### Receiving Events (`POST`)

Every incoming request is authenticated via the `X-Hub-Signature-256`
header — an HMAC-SHA256 signature of the raw request body, computed with
`WHATSAPP_APP_SECRET` (`verify_webhook_signature` in
`core/services/whatsapp_webhook.py`). Requests with a missing or invalid
signature are rejected with `403`. In development (`DEBUG=True`) with no
`WHATSAPP_APP_SECRET` configured, verification is skipped — production must
always have `WHATSAPP_APP_SECRET` set.

The view **always answers `200`**, even when internal processing fails —
returning a non-200 to Meta would trigger its retry logic and can eventually
get the webhook disabled.

### Event Processing (`handle_incoming_whatsapp_event`)

Every event — successfully processed or not — is logged first as a
`WhatsAppEvent` row (raw payload preserved for debugging/auditing), then
processed step by step, with every failure mode recorded in
`error_reason` rather than raising an unhandled exception (an unhandled
exception here could get the webhook disabled by Meta):

1. **Extract the message** from Meta's nested payload structure
   (`entry[0].changes[0].value.messages[0]`). If absent (e.g. a delivery
   status event, not an actual message) → recorded and skipped.
2. **Resolve the client/project** by matching the sender's phone number
   (normalized to E.164) against `Client.phone_number`. No match → recorded
   and skipped. A client with no project yet → also recorded and skipped.
3. **Check plan gating** (see below). Not included in the current plan →
   recorded and skipped, without creating a deposit.
4. **Create the deposit**:
   - `type: "text"` → `Deposit(source_type=whatsapp_live, raw_text=...)`.
   - `type: "audio"` or `"video"` → the media is downloaded from Meta in two
     steps (`download_whatsapp_media`): fetch a temporary URL from the
     `media_id`, then download the binary content from that URL, both
     using `WHATSAPP_ACCESS_TOKEN`. The file is then attached to a new
     `Deposit`.
   - Other types (image, document, contacts, sticker) are recognized but
     not yet handled — no deposit is created, and `error_reason` explains
     why.
5. On success: an `Activity` entry is logged immediately (so the dashboard
   shows activity before AI processing finishes), and the deposit is queued
   into the [processing pipeline](ai-pipeline.md).

### Plan Gating

`_plan_includes_live_webhook(owner)` checks whether the owner's active plan
includes the `"Live WhatsApp webhook"` feature (see
`apps/billing/plans.py`). Currently:

| Plan | Live webhook included? |
|---|---|
| Starter | No |
| Pro | Yes |
| Business | Yes |

A Starter-plan user can still use **chat export import** freely — the plan
gate only applies to the live webhook path. If a message arrives for a
Starter user, the event is logged with a clear `error_reason` explaining the
plan restriction, and no deposit is created.

## Configuration Reference

| Variable | Used for |
|---|---|
| `WHATSAPP_VERIFY_TOKEN` | Webhook subscription verification (`GET`) |
| `WHATSAPP_ACCESS_TOKEN` | Downloading media referenced in incoming messages |
| `WHATSAPP_APP_SECRET` | Verifying the `X-Hub-Signature-256` signature on incoming events (`POST`) |

Obtain these from a Meta developer app:
https://developers.facebook.com/docs/whatsapp/cloud-api
