# Deployment

Clausio ships as a set of Docker images orchestrated by Docker Compose, with
separate configurations for local development and production.

## Docker Images

Both `backend/Dockerfile` and `frontend/Dockerfile` use multi-stage builds
so the same Dockerfile serves development and production with different
build targets.

### Backend (`backend/Dockerfile`)

| Stage | Purpose |
|---|---|
| `base` | Python 3.12-slim, system dependencies (`libpq-dev`, `gcc`, `curl`), Poetry installed. Also re-points `apt` at a Cloudflare-hosted Debian mirror, since `*.debian.org` is throttled or blocked on some networks even over HTTPS |
| `dev` | Installs **all** dependencies (including dev group: pytest, ruff, mypy…), runs `python manage.py runserver` |
| `prod` | Installs **only** main dependencies (`poetry install --only main`), runs `collectstatic`, and serves via **Gunicorn** (`gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3`) |

### Frontend (`frontend/Dockerfile`)

| Stage | Purpose |
|---|---|
| `base` | Node 20-slim |
| `dev` | `npm install` + `npm run dev -- --host 0.0.0.0` (Vite dev server with hot reload) |
| `build` | `npm install` + `npm run build` (produces `/app/dist`) |
| `prod` | Copies the `build` stage's `dist/` output into an `nginx:alpine` image and serves it with Nginx on port 80 |

In practice, the production frontend build is intended to be served via a
static host (Vercel, Nginx, a CDN, etc.) rather than run continuously as a
container — see the note in `docker-compose.prod.yml`.

## Local Development — `docker-compose.yml`

```bash
docker compose up --build
```

Services started:

| Service | Image / Build | Port |
|---|---|---|
| `db` | `pgvector/pgvector:pg16` | `5432` |
| `redis` | `redis:7-alpine` | `6379` |
| `backend` | `backend/Dockerfile`, target `dev` | `8000` |
| `celery_worker` | `backend/Dockerfile`, target `dev` — `celery -A config worker -l info` | — |
| `frontend` | `frontend/Dockerfile`, target `dev` | `5173` |
| `n8n` | `n8nio/n8n:latest` | `5678` |

`backend` and `celery_worker` both wait on `db` and `redis` health checks
(`pg_isready`, `redis-cli ping`) before starting. Source directories are
bind-mounted (`./backend:/app`, `./frontend:/app`) for hot reload; the
frontend additionally excludes `node_modules` from the mount
(`/app/node_modules`) so the container's own install isn't shadowed by the
host's.

n8n runs with HTTP basic auth (`N8N_BASIC_AUTH_USER=admin`,
`N8N_BASIC_AUTH_PASSWORD=change_me_dev_only`) — **change this password**
before exposing n8n outside of local development.

## Production — `docker-compose.prod.yml`

Applied as an override on top of `docker-compose.yml`:

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up --build
```

Overrides:

- `backend` and `celery_worker` build with target `prod` (Gunicorn, no dev
  dependencies).
- `frontend` builds with target `prod`, but its `command` is intentionally a
  no-op echo — the built static assets are meant to be deployed to a static
  host, not served long-running from this container.

### Django Production Settings (`config/settings/production.py`)

Extends `config/settings/base.py` with:

```python
DEBUG = False
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
```

Select it explicitly via `DJANGO_SETTINGS_MODULE=config.settings.production`
(the default, used by `manage.py` and `docker-compose.yml`'s dev target, is
`config.settings.local`, which sets `DEBUG=True` and `ALLOWED_HOSTS=["*"]`
— **never** use `local` settings in production).

### Required Environment Variables in Production

On top of the values already listed in the root
[`README.md`](../README.md#environment-variables):

- `DJANGO_SECRET_KEY` — must be a strong, unique secret (never the
  `.env.example` default).
- `DJANGO_ALLOWED_HOSTS` — must list the real production domain(s), not `*`.
- `CORS_ALLOWED_ORIGINS` — must list the real frontend origin, served over
  HTTPS.
- `WHATSAPP_APP_SECRET` — **must** be set in production; without it,
  webhook signature verification only passes when `DEBUG=True`, which
  production settings disable, so incoming webhook events would be rejected
  outright.
- A real e-mail backend — the default
  `django.core.mail.backends.console.EmailBackend` only prints emails to the
  container logs; production needs either the Resend API (`RESEND_API_KEY`,
  `DEFAULT_FROM_EMAIL`) or SMTP credentials (`EMAIL_HOST`,
  `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`). SMTP is a viable fallback that
  needs no domain verification, but note that classic SMTP ports can be
  blocked on some free hosting providers (Render in particular) — re-test at
  deployment time.

### Database & Storage in Production

- PostgreSQL: any managed Postgres with the `pgvector` extension available
  works (e.g. Supabase), or the same `pgvector/pgvector:pg16` image
  self-hosted. Point `DATABASE_URL` at it.
- Media files (`MEDIA_ROOT`/`MEDIA_URL`): Django only serves media directly
  from disk when `DEBUG=True` (see `config/urls.py`). In production, uploads
  (avatars, deposit files, draft images) must be served through a proper web
  server or object storage (e.g. S3) — the current `STORAGES["default"]`
  setting (`FileSystemStorage`) would need to be swapped for a storage
  backend appropriate to the chosen provider.
- Static files: served via **WhiteNoise**
  (`whitenoise.storage.CompressedManifestStaticFilesStorage`), already
  wired into `MIDDLEWARE` and `STORAGES["staticfiles"]` — no extra
  configuration needed beyond running `collectstatic` (already part of the
  `prod` Docker stage).

## Migrations

Always run migrations as a separate step after deploying a new backend
image — they are **not** run automatically by the `prod` container command:

```bash
docker compose exec backend python manage.py migrate
```

## CI

Every push/PR to `main` or `dev` runs the backend and frontend CI pipelines
(`.github/workflows/backend-ci.yml`, `.github/workflows/frontend-ci.yml`):
lint, migration-check, tests, and (frontend) a production build. See
[`CONTRIBUTING.md`](../CONTRIBUTING.md) for the branching and merge policy
tied to these checks, and [`docs/testing.md`](testing.md) for what the test
suites cover.
