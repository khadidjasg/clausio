# Testing

## Backend

Framework: **pytest** + **pytest-django**, configured in
`backend/pyproject.toml`:

```toml
[tool.pytest.ini_options]
DJANGO_SETTINGS_MODULE = "config.settings.local"
python_files = "test_*.py"
testpaths = ["tests", "apps"]
addopts = "--cov=core --cov=apps --cov-report=term-missing"
```

Coverage is measured on `core/` and `apps/` on every run.

### Running Tests

```bash
# Full suite, with coverage report
docker compose exec backend poetry run pytest

# A single file
docker compose exec backend poetry run pytest tests/unit/test_spec_sections.py

# A single test
docker compose exec backend poetry run pytest tests/integration/test_whatsapp_webhook.py::test_webhook_verification_returns_challenge
```

### Layout — `backend/tests/`

```
tests/
├── conftest.py       # Shared fixtures (see below)
├── unit/              # core/domain and core/services — mocked, fast, no HTTP
│   ├── test_spec_sections.py
│   ├── test_spec_editor.py
│   ├── test_whatsapp_export_parser.py
│   ├── test_whatsapp_media_download.py
│   └── test_resend_email_backend.py
└── integration/       # Full API tests — real test database, via APIClient
    ├── test_accounts_api.py
    ├── test_social_auth.py
    ├── test_password_reset.py
    ├── test_clients_api.py
    ├── test_deposits_api.py
    ├── test_whatsapp_import.py
    ├── test_whatsapp_webhook.py
    ├── test_editor_project_tag.py
    ├── test_billing.py
    └── test_hardening.py
```

This mirrors the `core/domain` + `core/services` vs. `apps/` split described
in [`docs/architecture.md`](architecture.md): **unit** tests exercise the
Django-independent domain and service logic directly (no database, no HTTP
client, dependencies mocked); **integration** tests go through the real
`APIClient` against a real (test) PostgreSQL database, exercising
serializers, permissions, and URL routing end to end.

### Shared Fixtures (`tests/conftest.py`)

| Fixture | Provides |
|---|---|
| `api_client` | A plain, unauthenticated `rest_framework.test.APIClient` |
| `user` | A test user (`test@clausio.dev`) with `email_verified=True`, ready to log in |
| `authenticated_client` | `api_client` pre-authenticated as `user` via `force_authenticate` |
| `_reset_throttle_cache` (autouse) | Clears the shared cache before and after every test, so DRF throttle rate counters (`auth`, `whatsapp_webhook`) never bleed between test cases and cause spurious `429`s |

### Writing a New Test

- **Unit test** (`tests/unit/`) — for logic in `core/domain/` or
  `core/services/`. No `@pytest.mark.django_db` needed unless it touches the
  ORM; external clients (Groq, Gemini, `requests`) should be mocked with
  `unittest.mock.patch`, following the pattern in
  `tests/integration/test_whatsapp_webhook.py`.
- **Integration test** (`tests/integration/`) — for anything reachable via
  an API endpoint. Mark with `@pytest.mark.django_db`, use `api_client` or
  `authenticated_client`, and assert on `response.status_code` and
  `response.data`/`response.json()`. Prefer overriding settings inline via
  the `settings` fixture (e.g. `settings.WHATSAPP_VERIFY_TOKEN = "..."`)
  over hardcoding values in `config/settings/`.

### What `test_hardening.py` Covers

A dedicated integration test file for cross-cutting security concerns —
ownership checks (IDOR protection), permission boundaries, and abuse-prevention
behavior that doesn't naturally belong to a single feature's test file (e.g.
`test_accounts_api.py` or `test_clients_api.py`).

### Static Analysis

```bash
docker compose exec backend poetry run ruff check .
```

Configured in `backend/pyproject.toml`: line length 100, target Python 3.12,
`migrations/` excluded, rule set `["E", "F", "I", "UP", "B"]`. This same
command, plus a migration-drift check
(`manage.py makemigrations --check --dry-run`), runs in
`.github/workflows/backend-ci.yml` on every push/PR to `main`/`dev`.

## Frontend

Framework: **Vitest** + **@testing-library/react**, configured via
`vite.config.ts` and `src/tests/setup.ts`.

### Running Tests

```bash
# Single run (used in CI)
docker compose exec frontend npm run test

# Watch mode (local development)
docker compose exec frontend npm run test:watch
```

### Layout — `frontend/src/tests/`

```
src/tests/
├── setup.ts        # Testing Library / jsdom setup, imported by every test run
└── App.test.tsx     # App-level smoke test
```

Component- or hook-level tests, when added, are expected to live alongside
the code they test or under `src/tests/`, following the existing
`*.test.tsx` naming convention picked up by Vitest.

### Static Analysis & Build Check

```bash
docker compose exec frontend npm run lint     # ESLint, zero warnings allowed
docker compose exec frontend npm run build    # tsc -b && vite build
```

Both, plus `npm run test`, run in `.github/workflows/frontend-ci.yml` on
every push/PR to `main`/`dev` — a failing build here means real type errors,
not just style issues.

## CI Enforcement

Neither pipeline is optional: per [`CONTRIBUTING.md`](../CONTRIBUTING.md), a
pull request with a red CI check must not be merged, regardless of whether
the code appears to work locally. Both workflows only trigger on changes
under their respective `backend/**` or `frontend/**` paths, so an
unrelated documentation-only change does not need to wait on either suite.
