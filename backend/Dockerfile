# ---- Base stage ----
FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 POETRY_VIRTUALENVS_CREATE=false
WORKDIR /app
# Some ISPs/networks throttle or block *.debian.org (seen even over HTTPS).
# Switch apt to a Cloudflare-hosted Debian mirror, which is effectively
# unblockable without breaking a large chunk of the internet.
RUN sed -i \
    -e 's|deb.debian.org|cloudflaremirrors.com|g' \
    -e 's|security.debian.org|cloudflaremirrors.com|g' \
    /etc/apt/sources.list.d/debian.sources
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev gcc curl \
    && rm -rf /var/lib/apt/lists/*
RUN pip install poetry

# ---- Dev stage (hot reload, dev deps included) ----
FROM base AS dev
COPY pyproject.toml ./
RUN poetry install --no-root
COPY . .
EXPOSE 8000
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]

# ---- Prod stage (lighter image, no dev deps) ----
FROM base AS prod
COPY pyproject.toml ./
RUN poetry install --no-root --only main
COPY . .
RUN python manage.py collectstatic --noinput --settings=config.settings.production || true
EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3"]
