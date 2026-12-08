"""
Django settings for the sagalhaider.com project.

Technical choices per Stage 3 documentation (RNCP portfolio project):
- Backend: Django
- Database: SQL via Django ORM (SQLite for dev, Postgres-ready for prod)
- NoSQL: Redis, used for rate limiting on public endpoints
  (/demandes, /chatbot/message) -- CP6
- Frontend: Django templates (server-rendered)
- Admin auth: native Django sessions
- Password hashing: Argon2 (PBKDF2 kept as fallback for old hashes)
"""

import os
from pathlib import Path

import dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

dotenv.load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY", "dev-insecure-secret-key-change-in-prod"
)

DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"

ALLOWED_HOSTS = [h.strip() for h in os.environ.get(
    "DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1"
).split(",") if h.strip()]

CSRF_TRUSTED_ORIGINS = [
    f"https://{h}" for h in ALLOWED_HOSTS
    if h not in ("localhost", "127.0.0.1")
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Local apps
    "core",
    "realisations",
    "servicerequests",
    "chatbot",
    "accounts",
    "axes",
    "django_otp",
    "django_otp.plugins.otp_totp",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django_otp.middleware.OTPMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "axes.middleware.AxesMiddleware",
]

AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",
    "django.contrib.auth.backends.ModelBackend",
]

# Password hashing: Argon2 (memory-hard, recommended by Django).
# PBKDF2 kept second so existing hashes still work and get
# upgraded to Argon2 on next login.
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]

# django-axes: locks out an IP after too many failed login attempts
AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = 1  # hour(s)
AXES_LOCKOUT_PARAMETERS = ["ip_address", "username"]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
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

# --- Database (SQL via Django ORM) ---
# SQLite for local dev; set DATABASE_URL-style env vars in prod
# (VPS Postgres or MySQL).
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}
if os.environ.get("DB_ENGINE") == "postgres":
    DATABASES["default"] = {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("DB_NAME", "sagalhaider"),
        "USER": os.environ.get("DB_USER", "sagalhaider"),
        "PASSWORD": os.environ.get("DB_PASSWORD", ""),
        "HOST": os.environ.get("DB_HOST", "localhost"),
        "PORT": os.environ.get("DB_PORT", "5432"),
    }

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation."
        "UserAttributeSimilarityValidator"
    },
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {
        "NAME": "django.contrib.auth.password_validation."
        "CommonPasswordValidator"
    },
    {
        "NAME": "django.contrib.auth.password_validation."
        "NumericPasswordValidator"
    },
]

LANGUAGE_CODE = "fr-fr"
TIME_ZONE = "Europe/Paris"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "media/"
# File storage on the VPS filesystem, per Stage 3 doc
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- NoSQL: Redis, used for rate limiting (CP6) ---
REDIS_URL = os.environ.get("REDIS_URL", "redis://127.0.0.1:6379/0")
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
    },
    "ratelimit": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": REDIS_URL,
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
        },
    },
}
# In dev without a Redis server running, fall back to local memory so the
# site still works; rate limiting logic itself is identical either way.
if os.environ.get("REDIS_DISABLED") == "1":
    CACHES["ratelimit"] = CACHES["default"]

# --- Email (SMTP, Gmail) ---
EMAIL_BACKEND = os.environ.get(
    "EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend"
)
EMAIL_HOST = os.environ.get("EMAIL_HOST", "smtp.gmail.com")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
EMAIL_USE_TLS = True
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
DEFAULT_FROM_EMAIL = os.environ.get(
    "DEFAULT_FROM_EMAIL", "haidersagallouise@gmail.com"
)

# --- Anthropic API (chatbot fallback) ---
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")

# --- Rate limiting thresholds ---
RATE_LIMIT_DEMANDES = "5/h"       # per IP, on POST /demandes
RATE_LIMIT_CHATBOT = "20/h"       # per IP, on POST /chatbot/message
RATE_LIMIT_LOGIN = "10/h"         # per IP, on POST /login

LOGIN_URL = "/login"
LOGIN_REDIRECT_URL = "/admin/dashboard"

# Chilemme's proxy terminates HTTPS and forwards plain HTTP to nginx;
# this tells Django to trust the X-Forwarded-Proto header instead.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

CSRF_COOKIE_SECURE = not DEBUG
SESSION_COOKIE_SECURE = not DEBUG

# Additional hardening (skipped in local DEBUG mode so dev isn't broken)
SECURE_SSL_REDIRECT = not DEBUG
# 1 week; raise later once everything is confirmed stable
SECURE_HSTS_SECONDS = 604800 if not DEBUG else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = not DEBUG
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"

# Logging: tracks security failures (failed logins, server errors)
os.makedirs(BASE_DIR / "logs", exist_ok=True)

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{asctime} {levelname} {name} {message}",
            "style": "{",
        },
    },
    "handlers": {
        # One file per day, kept 6 months (GDPR: logs contain IPs).
        "file": {
            "level": "WARNING",
            "class": "logging.handlers.TimedRotatingFileHandler",
            "filename": BASE_DIR / "logs" / "security.log",
            "when": "midnight",
            "backupCount": 180,
            "formatter": "verbose",
        },
        "console": {"level": "INFO", "class": "logging.StreamHandler"},
    },
    "loggers": {
        "django.security": {
            "handlers": ["file", "console"],
            "level": "WARNING",
            "propagate": False,
        },
        "django.request": {
            "handlers": ["file", "console"],
            "level": "ERROR",
            "propagate": False,
        },
        "axes": {
            "handlers": ["file", "console"],
            "level": "WARNING",
            "propagate": False,
        },
    },
}
SECURE_BROWSER_XSS_FILTER = True

# Chatbot LLM model tier: "low" for dev/tests (cheap, fast), "high" for
# demos (better answers). Falls back to "low" for any unknown value.
CHATBOT_MODEL_TIER = os.environ.get("CHATBOT_MODEL_TIER", "low")
ANTHROPIC_MODELS = {
    "low": "claude-haiku-4-5-20251001",
    "high": "claude-sonnet-5",
}
ANTHROPIC_MODEL = ANTHROPIC_MODELS.get(
    CHATBOT_MODEL_TIER, ANTHROPIC_MODELS["low"]
)

# --- Captcha: Cloudflare Turnstile on the public request form ---
# Empty in dev/tests: verification is skipped. Set it in production.
TURNSTILE_SECRET_KEY = os.environ.get("TURNSTILE_SECRET_KEY", "")
