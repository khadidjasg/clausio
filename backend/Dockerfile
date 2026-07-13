# ---- Stage de base ----
FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 POETRY_VIRTUALENVS_CREATE=false
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev gcc curl \
    && rm -rf /var/lib/apt/lists/*
RUN pip install poetry

# ---- Stage dev (hot reload, deps de dev incluses) ----
FROM base AS dev
COPY pyproject.toml ./
RUN poetry install --no-root
COPY . .
EXPOSE 8000
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]

# ---- Stage prod (image plus legere, sans deps de dev) ----
FROM base AS prod
COPY pyproject.toml ./
RUN poetry install --no-root --only main
COPY . .
RUN python manage.py collectstatic --noinput --settings=config.settings.production || true
EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3"]
