"""
Django settings for Talent Opportunity Hub.

This is the base development settings file suitable for both local development
and containerized development. For production, use settings-prod.py.
"""

import os
from pathlib import Path

from decouple import config

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Environment detection
# Check if running in a container environment
IN_CONTAINER = (
    os.path.exists("/.dockerenv")
    or os.path.exists("/run/.containerenv")  # Podman containers
    or config("CONTAINER_ENV", default=False, cast=bool)
)

# SECURITY WARNING: keep the secret key used in production secret!
# Use a development-specific key (never use in production)
SECRET_KEY = config(
    "DJANGO_SECRET_KEY",
    default="django-insecure-dev-ca1e2-%8e=oiz0i&j#w)wc7j$d72(va^2%#rpe-5o2p*pnk@oi",
)

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = config("DJANGO_DEBUG", default=True, cast=bool)

# Allow all hosts for development (including container access)
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "0.0.0.0", "django"]

# URL configuration
# Get URL prefix from environment
URL_PREFIX = os.getenv("URL_PREFIX", "").strip("/")

# Set ASGI prefix if not set (important for WebSockets/async views)
asgi_path_prefix = os.getenv("ASGI_PATH_PREFIX", URL_PREFIX)
os.environ["ASGI_PATH_PREFIX"] = asgi_path_prefix

# Ensure URL_PREFIX starts with / if it exists
if URL_PREFIX and not URL_PREFIX.startswith("/"):
    URL_PREFIX = "/" + URL_PREFIX

# Update static and media URLs with prefix
if URL_PREFIX:
    STATIC_URL = f"{URL_PREFIX}/static/"
    MEDIA_URL = f"{URL_PREFIX}/media/"

    # Update login/logout redirects
    LOGIN_URL = f"{URL_PREFIX}/login/"
    LOGIN_REDIRECT_URL = f"{URL_PREFIX}/"
    LOGOUT_REDIRECT_URL = f"{URL_PREFIX}/login"
else:
    # No prefix (development or different deployment)
    STATIC_URL = "/static/"
    MEDIA_URL = "/media/"
    LOGIN_URL = "/login/"
    LOGIN_REDIRECT_URL = "/"
    LOGOUT_REDIRECT_URL = "/login/"


# Application definition
INSTALLED_APPS = [
    "web",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third-party apps
    "crispy_forms",
    "crispy_bootstrap5",
    # Local apps
    "core",
    "api",
    "utils",
]

# Allow login via email or username
AUTHENTICATION_BACKENDS = [
    "core.auth_backends.EmailOrUsernameModelBackend",
    "django.contrib.auth.backends.ModelBackend",
]

# Custom user model
AUTH_USER_MODEL = "core.User"

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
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
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"


# Database
# https://docs.djangoproject.com/en/5.2/ref/settings/#databases


# Use PostgreSQL if DATABASE_URL is provided, otherwise default to SQLite
DATABASE_URL = config("DATABASE_URL", default=None)
if DATABASE_URL:
    import dj_database_url

    DATABASES = {"default": dj_database_url.parse(DATABASE_URL)}
elif config("DB_HOST", default=None):
    # Use PostgreSQL if DB_HOST is configured
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": config("DB_NAME", default="talent_hub_dev"),
            "USER": config("DB_USER", default="developer"),
            "PASSWORD": config("DB_PASSWORD", default="devpass"),
            "HOST": config("DB_HOST"),
            "PORT": config("DB_PORT", default="5432"),
        }
    }
else:
    # Default to SQLite for local development
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": str(BASE_DIR / "db.sqlite3"),
        }
    }


# Password validation
# https://docs.djangoproject.com/en/5.2/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


# Internationalization
LANGUAGE_CODE = "en-us"
TIME_ZONE = config("TIME_ZONE", default="America/St_Johns")  # Newfoundland time
USE_I18N = True
USE_TZ = True


# Default primary key field type
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Development-specific settings
INTERNAL_IPS = [
    "127.0.0.1",
]

# Crispy Forms configuration
CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"
CRISPY_TEMPLATE_PACK = "bootstrap5"

# Email configuration for development
# Automatically adapts to environment: MailHog in containers, console for local dev
if IN_CONTAINER and not config("EMAIL_BACKEND", default=None):
    # Container environment - use MailHog if available
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST = config("EMAIL_HOST", default="mailhog")
    EMAIL_PORT = config("EMAIL_PORT", default=1025, cast=int)
    EMAIL_USE_TLS = config("EMAIL_USE_TLS", default=False, cast=bool)
    EMAIL_HOST_USER = config("EMAIL_HOST_USER", default="")
    EMAIL_HOST_PASSWORD = config("EMAIL_HOST_PASSWORD", default="")
else:
    # Local development - use console backend (prints emails to terminal)
    EMAIL_BACKEND = config(
        "EMAIL_BACKEND", default="django.core.mail.backends.console.EmailBackend"
    )
    EMAIL_HOST = config("EMAIL_HOST", default="localhost")
    EMAIL_PORT = config("EMAIL_PORT", default=25, cast=int)
    EMAIL_USE_TLS = config("EMAIL_USE_TLS", default=False, cast=bool)
    EMAIL_HOST_USER = config("EMAIL_HOST_USER", default="")
    EMAIL_HOST_PASSWORD = config("EMAIL_HOST_PASSWORD", default="")

DEFAULT_FROM_EMAIL = config("DEFAULT_FROM_EMAIL", default="noreply@dev.local")


# Cache configuration (simple local memory cache for development)
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "unique-snowflake-dev",
    }
}

# Logging configuration for development
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{levelname} {asctime} {module} {process:d} {thread:d} {message}",
            "style": "{",
        },
        "simple": {
            "format": "{levelname} {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "simple",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
    "loggers": {
        "django": {
            "handlers": ["console"],
            "level": config("DJANGO_LOG_LEVEL", default="INFO"),
            "propagate": False,
        },
        "talent_opportunity_hub": {
            "handlers": ["console"],
            "level": config("APP_LOG_LEVEL", default="DEBUG"),
            "propagate": False,
        },
        "utils": {
            "handlers": ["console"],
            "level": config("UTILS_LOG_LEVEL", default="DEBUG"),
            "propagate": False,
        },
        "core": {
            "handlers": ["console"],
            "level": config("CORE_LOG_LEVEL", default="DEBUG"),
            "propagate": False,
        },
        "web": {
            "handlers": ["console"],
            "level": config("WEB_LOG_LEVEL", default="DEBUG"),
            "propagate": False,
        },
        "api": {
            "handlers": ["console"],
            "level": config("API_LOG_LEVEL", default="DEBUG"),
            "propagate": False,
        },
    },
}

# File upload settings (more lenient for development)
FILE_UPLOAD_MAX_MEMORY_SIZE = 10485760  # 10MB
DATA_UPLOAD_MAX_MEMORY_SIZE = 10485760  # 10MB
