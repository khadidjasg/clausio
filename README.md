# Clausio

Clausio turns freelance/agency client conversations into ready-to-edit project
specifications ("cahiers des charges"). It ingests meeting recordings (audio/video)
and WhatsApp conversations (live webhook or exported chat), transcribes and
analyzes them with AI, and produces a structured, editable specification
document — instead of a freelancer manually writing one from memory after
every client call.

## Table of Contents

- [Key Features](#key-features)
- [Tech Stack](#tech-stack)
- [Architecture](#architecture)
- [Repository Structure](#repository-structure)
- [Getting Started](#getting-started)
- [Environment Variables](#environment-variables)
- [Running Tests](#running-tests)
- [API Documentation](#api-documentation)
- [Documentation Index](#documentation-index)
- [License](#license)

## Key Features

- **Multi-source ingestion** — upload a meeting recording (audio/video),
  import a WhatsApp chat export (`.zip`), or receive live WhatsApp Business
  messages via webhook.
- **AI-generated specifications** — transcription (Whisper via Groq, or
  Gemini's native multimodal input) followed by structured generation of a
  7-section specification document (context, objectives, scope, constraints,
  timeline, budget, deliverables).
- **AI-assisted editing** — refine any generated document with a
  natural-language instruction (`POST /api/specs/:id/ask-ai/`), on top of
  full manual editing in a rich-text editor.
- **Client & project management** — CRUD for clients and projects, with
  status tracking (Draft / Processing / Completed) and automatic progress
  computation.
- **Activity feed** — a running, capped log of what happened on the account
  (uploads, AI generations, edits), surfaced on the dashboard.
- **Authentication** — email/password (with email verification and password
  reset) plus Google and GitHub OAuth, backed by JWT access/refresh tokens.
- **Plan-gated billing (stub)** — three tiers (Starter / Pro / Business)
  enforced on project quotas and on the live WhatsApp webhook feature; no
  real payment processor is wired in yet.
- **Optional automation via n8n** — external, non-critical integrations
  (Slack notifications, Notion export, reminder emails) can be built as n8n
  workflows without touching the core pipeline.

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React 18 + Vite + TypeScript + Tailwind CSS |
| Backend | Django 5 + Django REST Framework + Poetry |
| Database | PostgreSQL 16 (+ pgvector extension) |
| Cache / task queue | Redis + Celery |
| AI | Groq (Whisper large-v3 + Llama 3.3) and Gemini 2.0 Flash (multimodal) |
| Auth | JWT (`djangorestframework-simplejwt`), Google & GitHub OAuth |
| External automation | n8n |
| API docs | drf-spectacular (OpenAPI / Swagger UI) |
| Containerization | Docker & Docker Compose |

## Architecture

The backend follows a layered architecture that keeps business logic
independent of Django and of any single AI provider:

```
backend/
├── apps/                  # Django REST endpoints (thin views, serializers)
│   ├── accounts/          # Auth: register, login, OAuth, email/password flows
│   ├── clients/           # Clients and Projects
│   ├── deposits/          # Raw material (audio/video/WhatsApp) + Celery task
│   ├── specs/              # Generated specification documents + revisions
│   ├── editor/            # User's scratch/draft document (rich-text editor)
│   ├── integrations/      # WhatsApp Business webhook
│   ├── billing/           # Plans, subscriptions, billing history (stub)
│   ├── activity/          # Read-only activity feed
│   └── settings/          # User preferences, workspace & system settings
├── core/
│   ├── domain/             # Pure business logic, no Django dependency
│   ├── services/           # Orchestration (AI pipeline, editing, webhook)
│   └── infrastructure/     # External clients (Groq, Gemini)
└── tests/
    ├── unit/               # Tests for domain/ and services/ (mocked, fast)
    └── integration/        # API tests (real test database)
```

See [`docs/architecture.md`](docs/architecture.md) for the full rationale
behind this structure, and [`docs/ai-pipeline.md`](docs/ai-pipeline.md) for
how a deposit turns into a specification document.

## Repository Structure

```
Clausio/
├── backend/          # Django REST API
├── frontend/          # React + Vite single-page application
├── n8n/workflows/     # Optional n8n workflow exports (external integrations)
├── docs/              # Project documentation (this folder)
├── docker-compose.yml         # Local development stack
├── docker-compose.prod.yml    # Production stack
└── .github/workflows/         # CI pipelines (backend & frontend)
```

## Getting Started

### Prerequisites

- Docker and Docker Compose
- Free API keys for [Groq](https://console.groq.com) and
  [Google AI Studio](https://aistudio.google.com) (Gemini) if you want the AI
  pipeline to actually run
- A [Meta developer app](https://developers.facebook.com/docs/whatsapp/cloud-api)
  if you want to test the live WhatsApp webhook (optional — WhatsApp export
  import works without it)

### Quick Start

1. Copy the environment files:
   ```bash
   cp backend/.env.example backend/.env
   cp frontend/.env.example frontend/.env
   ```
2. Fill in `backend/.env` — at minimum `GROQ_API_KEY` and/or `GEMINI_API_KEY`
   for the AI pipeline to work. See [Environment Variables](#environment-variables).
3. Start the stack:
   ```bash
   docker compose up --build
   ```
4. Apply migrations and create an admin user (in another terminal):
   ```bash
   docker compose exec backend python manage.py migrate
   docker compose exec backend python manage.py createsuperuser
   ```

### Access

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| API | http://localhost:8000/api |
| API docs (Swagger UI) | http://localhost:8000/api/docs |
| Django admin | http://localhost:8000/admin |
| n8n | http://localhost:5678 |

For production deployment (multi-stage Docker builds, `docker-compose.prod.yml`,
Gunicorn, WhiteNoise), see [`docs/deployment.md`](docs/deployment.md).

## Environment Variables

The full, authoritative list lives in `backend/.env.example` and
`frontend/.env.example`. Summary of what each key controls:

| Variable | Purpose |
|---|---|
| `DJANGO_SECRET_KEY` | Django cryptographic signing key |
| `DJANGO_DEBUG` | Debug mode toggle |
| `DATABASE_URL` | PostgreSQL connection string |
| `REDIS_URL` | Redis connection string (cache, Celery broker & result backend) |
| `CORS_ALLOWED_ORIGINS` | Origins allowed to call the API from the browser |
| `GROQ_API_KEY` | Enables Whisper transcription + Llama generation |
| `GEMINI_API_KEY` | Enables the Gemini multimodal pipeline (alternative to Groq) |
| `WHATSAPP_VERIFY_TOKEN` | Shared secret used by Meta to verify the webhook subscription |
| `WHATSAPP_ACCESS_TOKEN` | Bearer token used to download WhatsApp media |
| `WHATSAPP_APP_SECRET` | Used to verify the `X-Hub-Signature-256` header on incoming events |
| `GOOGLE_OAUTH_CLIENT_ID` | Google Sign-In |
| `GITHUB_OAUTH_CLIENT_ID` / `GITHUB_OAUTH_CLIENT_SECRET` | GitHub Sign-In |
| `VITE_API_BASE_URL` (frontend) | Base URL the SPA uses to reach the API |

See [`docs/authentication.md`](docs/authentication.md) for how the OAuth keys
are used, and [`docs/whatsapp-integration.md`](docs/whatsapp-integration.md)
for the WhatsApp-specific keys.

## Running Tests

```bash
# Backend (pytest, with coverage on core/ and apps/)
docker compose exec backend poetry run pytest

# Frontend (vitest)
docker compose exec frontend npm run test
```

See [`docs/testing.md`](docs/testing.md) for the test layout and conventions.

## API Documentation

The full, always-up-to-date API reference is generated automatically by
`drf-spectacular` from the code and served at `/api/docs` (Swagger UI) and
`/api/schema` (raw OpenAPI schema). [`docs/api-reference.md`](docs/api-reference.md)
gives a narrative overview of every endpoint group for readers who prefer
plain Markdown.

## Documentation Index

| Document | Content |
|---|---|
| [`docs/architecture.md`](docs/architecture.md) | Layered backend architecture, request/processing flow, database choices |
| [`docs/data-model.md`](docs/data-model.md) | Every Django model, its fields, and its relationships |
| [`docs/api-reference.md`](docs/api-reference.md) | Endpoint-by-endpoint overview of the REST API |
| [`docs/authentication.md`](docs/authentication.md) | Email/password, email verification, password reset, Google & GitHub OAuth, JWT lifecycle |
| [`docs/ai-pipeline.md`](docs/ai-pipeline.md) | How a deposit becomes a specification document, Groq vs Gemini |
| [`docs/whatsapp-integration.md`](docs/whatsapp-integration.md) | Live webhook and chat-export import, plan gating |
| [`docs/spec-document-structure.md`](docs/spec-document-structure.md) | The 7 sections of a generated specification |
| [`docs/frontend-guide.md`](docs/frontend-guide.md) | Frontend structure, routing, state management, API layer |
| [`docs/deployment.md`](docs/deployment.md) | Docker images, Compose stacks, production settings |
| [`docs/testing.md`](docs/testing.md) | Test layout and how to run/write tests |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | Branching model, commit conventions, CI |
| [`n8n/workflows/README.md`](n8n/workflows/README.md) | Scope and examples of optional n8n automations |

## License

See [`LICENSE`](LICENSE).
