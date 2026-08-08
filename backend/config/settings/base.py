"""
Settings shared by all environments.
Sensitive values come from environment variables (.env), never hardcoded here.
"""

from datetime import timedelta
from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent.parent
env = environ.Env()
environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY = env("DJANGO_SECRET_KEY", default="dev-secret-key-to-change")
DEBUG = env.bool("DJANGO_DEBUG", default=False)
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third-party
    "rest_framework",
    "rest_framework_simplejwt",
    "corsheaders",
    "drf_spectacular",
    # Internal apps (each app = one business domain)
    "apps.accounts",
    "apps.clients",
    "apps.deposits",
    "apps.specs",
    "apps.editor",
    "apps.integrations",
    "apps.billing",
    "apps.activity",
    "apps.settings",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

DATABASES = {
    "default": env.db(
        "DATABASE_URL", default="postgres://clausio:clausio_dev_password@db:5432/clausio"
    )
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

AUTH_USER_MODEL = "accounts.User"

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Africa/Algiers"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- REST framework ---
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticated",),
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    # NOTE: no global pagination. The frontend expects raw JSON arrays for
    # list endpoints (/clients/, /projects/, /activity/, /billing/history/, ...),
    # not the {count, next, previous, results} envelope of PageNumberPagination.
    # If an endpoint ever needs pagination (high volume), set it explicitly on
    # that viewset (pagination_class = ...) and update the matching frontend
    # call to read .results — never enable it globally here.
    "DEFAULT_THROTTLE_RATES": {
        # Anti brute-force on the authentication endpoints (register/login/oauth).
        # Based on IP (AnonRateThrottle), since these endpoints are accessible without an account.
        "auth": "10/min",
        # Meta can send several messages quickly (normal burst),
        # but this endpoint must still be bounded against abuse/DoS.
        "whatsapp_webhook": "60/min",
    },
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(hours=1),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Clausio API",
    "DESCRIPTION": (
        "REST API for Clausio — generates specification documents from "
        "meeting recordings, WhatsApp exports, and client conversations.\n\n"
        "Authentication: obtain a JWT pair from `POST /api/auth/login/` "
        "(or the Google/GitHub OAuth endpoints) and send it as "
        "`Authorization: Bearer <access_token>`."
    ),
    "VERSION": "0.1.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    "SORT_OPERATIONS": False,
    "TAGS": [
        {
            "name": "Authentication",
            "description": (
                "Registration, login, email/password management, "
                "and OAuth (Google, GitHub)."
            ),
        },
        {"name": "Clients", "description": "Clients and their projects."},
        {
            "name": "Deposits",
            "description": (
                "Raw material (audio, video, WhatsApp exports) used to "
                "generate specification documents."
            ),
        },
        {
            "name": "Specifications",
            "description": (
                "AI-generated specification documents produced by "
                "the processing pipeline."
            ),
        },
        {
            "name": "Editor",
            "description": "The user's active scratch document (draft) and its sections/images.",
        },
        {
            "name": "Integrations",
            "description": "Inbound webhooks for third-party integrations (WhatsApp Business).",
        },
        {"name": "Billing", "description": "Plans, subscriptions, and billing history."},
        {"name": "Activity", "description": "Read-only activity feed for the dashboard."},
        {
            "name": "Settings",
            "description": "User preferences, workspace configuration, and system settings.",
        },
    ],
}

CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=["http://localhost:5173"])

# --- OAuth social login (Google / GitHub) ---
# These credentials are obtained at:
#  - Google: https://console.cloud.google.com/apis/credentials
#  - GitHub: https://github.com/settings/developers
# In production, callback URLs must be HTTPS with the real domain.
GOOGLE_OAUTH_CLIENT_ID = env("GOOGLE_OAUTH_CLIENT_ID", default="")
GITHUB_OAUTH_CLIENT_ID = env("GITHUB_OAUTH_CLIENT_ID", default="")
GITHUB_OAUTH_CLIENT_SECRET = env("GITHUB_OAUTH_CLIENT_SECRET", default="")

# --- Email ---
# Dev: emails are printed to "docker compose logs backend" instead of being
# actually sent. Replace with a real SMTP backend before going to production
# (e.g. django.core.mail.backends.smtp.EmailBackend + the provider's credentials).
EMAIL_BACKEND = env("EMAIL_BACKEND", default="django.core.mail.backends.console.EmailBackend")
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="onboarding@resend.dev")
RESEND_API_KEY = env("RESEND_API_KEY", default="")

# --- SMTP (e.g. Gmail with an app password) ---
# Alternative to Resend, requires no domain verification, but classic
# SMTP can be blocked on some free hosting providers (Render in
# particular) -> re-test at deployment time.
EMAIL_HOST = env("EMAIL_HOST", default="smtp.gmail.com")
EMAIL_PORT = env.int("EMAIL_PORT", default=587)
EMAIL_USE_TLS = env.bool("EMAIL_USE_TLS", default=True)
EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")

# --- Redis cache (shared across workers, required for reliable rate limiting) ---
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": env("REDIS_URL", default="redis://redis:6379/0"),
    }
}

# --- Celery ---
CELERY_BROKER_URL = env("REDIS_URL", default="redis://redis:6379/0")
CELERY_RESULT_BACKEND = env("REDIS_URL", default="redis://redis:6379/0")
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"

# --- External keys (AI, WhatsApp): read from the environment, never committed ---
GROQ_API_KEY = env("GROQ_API_KEY", default="")
GEMINI_API_KEY = env("GEMINI_API_KEY", default="")
WHATSAPP_VERIFY_TOKEN = env("WHATSAPP_VERIFY_TOKEN", default="")
WHATSAPP_ACCESS_TOKEN = env("WHATSAPP_ACCESS_TOKEN", default="")
WHATSAPP_APP_SECRET = env("WHATSAPP_APP_SECRET", default="")
