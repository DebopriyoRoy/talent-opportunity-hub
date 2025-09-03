# Implementation Documentation

This document outlines key technical implementation decisions and architectural patterns for the Talent Opportunity Hub application.

## URL Prefix Configuration

The application supports deployment under a URL prefix (subpath) to enable hosting multiple applications on the same domain.

### Overview

The URL prefix system allows the application to be deployed at paths like `/toh/` instead of the root `/`. This is essential for environments where multiple applications share a single domain through reverse proxy routing.

### Configuration

Set the `URL_PREFIX` environment variable:

```bash
# Deploy under /toh subpath
URL_PREFIX=/toh

# Deploy at root (default)
URL_PREFIX=
```

### Implementation Details

#### Settings Configuration
Both development (`config/settings.py`) and production (`config/settings-prod.py`) settings files include URL prefix handling:

```python
# Get URL prefix from environment
URL_PREFIX = os.getenv("URL_PREFIX", "").strip("/")

# Ensure URL_PREFIX starts with / if it exists
if URL_PREFIX and not URL_PREFIX.startswith("/"):
    URL_PREFIX = "/" + URL_PREFIX

# Update URLs with prefix
if URL_PREFIX:
    STATIC_URL = f"{URL_PREFIX}/static/"
    MEDIA_URL = f"{URL_PREFIX}/media/"
    LOGIN_URL = f"{URL_PREFIX}/login/"
    LOGIN_REDIRECT_URL = f"{URL_PREFIX}/"
    LOGOUT_REDIRECT_URL = f"{URL_PREFIX}/login/"
```

#### URL Pattern Routing
The main URL configuration (`config/urls.py`) dynamically wraps all patterns with the prefix:

```python
# Apply URL prefix if configured
if hasattr(settings, 'URL_PREFIX') and settings.URL_PREFIX:
    prefix = settings.URL_PREFIX.lstrip('/')
    urlpatterns = [
        path(f"{prefix}/", include(base_urlpatterns)),
    ]
else:
    urlpatterns = base_urlpatterns
```

#### Container Environment
The production container configuration (`podman-compose.prod.yml`) passes the environment variable:

```yaml
django:
  environment:
    - URL_PREFIX=${URL_PREFIX:-}
```

### Nginx Configuration

**Important**: Nginx should pass the full path (including prefix) to Django, not strip it.

```nginx
# Correct - keeps the prefix
location /toh/ {
    proxy_pass http://django_backend;
}

# Incorrect - strips the prefix
location /toh/ {
    proxy_pass http://django_backend/;  # Trailing slash strips prefix
}
```

### Effects of URL Prefix

When `URL_PREFIX=/toh` is set:
- Application accessible at `/toh/`
- Admin interface at `/toh/admin/`
- Static files served from `/toh/static/`
- Media files served from `/toh/media/`
- All Django `{% url %}` tags and `reverse()` calls include the prefix
- Login redirects to `/toh/login/`
- Health check available at `/toh/health/`

### Development vs Production

The implementation works identically in both environments:
- **Development**: Access via `http://localhost:8000/toh/`
- **Production**: Access via `https://domain.com/toh/`

No special environment detection is needed since both settings files handle the prefix consistently.

## Authentication System

### Custom Authentication Backend

The application uses a custom authentication backend (`core.auth_backends.EmailOrUsernameModelBackend`) that allows users to log in with either their email address or username.

```python
AUTHENTICATION_BACKENDS = [
    "core.auth_backends.EmailOrUsernameModelBackend",
    "django.contrib.auth.backends.ModelBackend",
]
```

### Custom User Model

Uses a custom user model (`core.User`) to support the application's specific requirements:

```python
AUTH_USER_MODEL = "core.User"
```

## Static File Handling

### Development
Uses Django's built-in static file serving with automatic file discovery.

### Production
Uses WhiteNoise for efficient static file serving without requiring a separate web server:

```python
MIDDLEWARE = [
    # ...
    "whitenoise.middleware.WhiteNoiseMiddleware",
    # ...
]

STORAGES = {
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}
```

Benefits:
- Automatic compression and caching headers
- Fingerprinted filenames for cache busting
- No separate Nginx static file configuration needed

## Database Configuration

### Development
- **SQLite** for local development (default)
- **PostgreSQL** if `DB_HOST` is configured
- **DATABASE_URL** support for cloud database connections

### Production
- **PostgreSQL** primary database
- **DATABASE_URL** override support for cloud deployments
- Connection pooling with `CONN_MAX_AGE = 60`
- SSL connection support via `DB_SSLMODE`

```python
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "CONN_MAX_AGE": 60,
        "OPTIONS": {
            "sslmode": config("DB_SSLMODE", default="prefer"),
        },
    }
}
```

## Container Architecture

### Multi-Stage Build
The container uses a multi-stage build process for optimization:
1. **Build stage**: Installs dependencies and builds the application
2. **Runtime stage**: Minimal runtime environment with only necessary components

### Package Management
Uses `uv` for fast and reliable Python package management:
- Deterministic dependency resolution
- Fast installation and caching
- Virtual environment management

### Health Checks
Built-in health check endpoint at `/health/` for container orchestration:
- Database connectivity verification
- Application responsiveness check
- Used by Podman/Docker health checks

## Security Configuration

### Development vs Production Security Headers

**Production** includes additional security middleware and headers:
```python
# Security settings for production
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"

# HTTPS settings (configurable)
SECURE_SSL_REDIRECT = config("SECURE_SSL_REDIRECT", default=False, cast=bool)
SECURE_HSTS_SECONDS = config("SECURE_HSTS_SECONDS", default=0, cast=int)
```

### CSRF Protection
Configurable trusted origins for cross-origin requests:
```python
CSRF_TRUSTED_ORIGINS = config("DJANGO_CSRF_TRUSTED_ORIGINS", default="", cast=Csv())
```

## Logging Configuration

### Adaptive Logging
Production logging automatically adapts based on available resources:
- **Console logging**: Always available
- **File logging**: Only if `/app/logs` directory exists and is writable

```python
FILE_LOGGING_AVAILABLE = os.path.exists(LOGS_DIR) and os.access(LOGS_DIR, os.W_OK)
```

### Log Rotation
File logging uses rotating file handlers to prevent disk space issues:
- Maximum file size: 50MB
- Backup count: 5 files
- Automatic rotation and cleanup

## Environment Detection

### Container Detection
Automatic detection of container environments for configuration adaptation:

```python
IN_CONTAINER = (
    os.path.exists("/.dockerenv")
    or os.path.exists("/run/.containerenv")  # Podman containers
    or config("CONTAINER_ENV", default=False, cast=bool)
)
```

### Email Backend Selection
Automatically selects appropriate email backend based on environment:
- **Container + MailHog**: SMTP backend for development email testing
- **Local development**: Console backend (prints to terminal)
- **Production**: Configurable SMTP backend

## Performance Optimizations

### Template Loading
- `APP_DIRS = True` for automatic template discovery
- Template caching in production
- Efficient template context processors

### Database Optimizations
- Connection pooling with `CONN_MAX_AGE`
- Prepared statement optimization
- SSL connection tuning

### Static File Optimizations
- WhiteNoise compression and caching
- Fingerprinted filenames for cache busting
- Efficient serving without separate web server

## Deployment Considerations

### Environment Variables
Key environment variables for deployment:
- `URL_PREFIX`: Application subpath
- `DJANGO_SECRET_KEY`: Cryptographic key (required in production)
- `DJANGO_ALLOWED_HOSTS`: Comma-separated list of allowed hostnames
- `DATABASE_URL`: Complete database connection string
- `DJANGO_CSRF_TRUSTED_ORIGINS`: Trusted origins for CSRF

### Container Volumes
- `/app/logs`: Application and database logs
- Database data volume for persistence
- No static file volumes needed (handled by WhiteNoise)

### Port Configuration
- Default: Port 8000
- Configurable via `DJANGO_PORT` and `PORT` environment variables
- Container exposes configured port for reverse proxy access

## Development Workflow Integration

### Package Management Commands
All development commands use `uv run` prefix for consistent environment:
```bash
uv run python manage.py runserver
uv run python manage.py migrate
uv run ruff check --fix
```

### Quality Gates
- Ruff for linting and formatting
- MyPy for type checking
- Django's built-in checks for deployment readiness
- Automated test execution

This implementation provides a robust, scalable foundation for both development and production deployment while maintaining consistency across environments.