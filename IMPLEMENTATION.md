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

## Administrative Functions

### Django Admin Interface

The application uses Django's built-in admin interface for platform administration, with custom configuration to support the application's specific data models and workflows.

#### Current User Admin Configuration

The User admin is configured in `core/admin.py` with the following current implementation:

```python
@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    # Extend base fieldsets with role field
    base_fieldsets = DjangoUserAdmin.fieldsets or ()
    fieldsets = tuple(base_fieldsets) + (("Role", {"fields": ("role",)}),)

    list_display = (
        "username",
        "email", 
        "first_name",
        "last_name",
        "role",
        "is_staff",
        "is_active",
    )
    # Extend base list_filter with role
    base_list_filter = DjangoUserAdmin.list_filter or ()
    list_filter = tuple(base_list_filter) + ("role",)
```

#### Known Issues and Limitations

**Email Verification Status**
- The system uses Django's built-in `is_active` field to track email verification
- Users are created with `is_active=False` during registration
- After email verification, `is_active=True` is set
- **Issue**: Admin shows generic "Active" status, not clear this represents email verification
- **Impact**: Administrators cannot easily identify unverified users

**Missing Fields in Admin**
- `terms_accepted_at` field exists in the User model but is not displayed in admin
- **Issue**: No visibility into when users accepted terms and privacy policies
- **Impact**: Cannot verify compliance or troubleshoot terms acceptance issues

**Email Verification Token Management**
- `EmailVerificationToken` model exists but is not registered in admin
- **Issue**: No admin interface for viewing or managing verification tokens
- **Impact**: Cannot debug email verification issues or check token status

#### Required Improvements

The following improvements are needed to support proper administrative functions:

1. **Clear Verification Status Display**
   - Add custom admin method to show "Email Verified" instead of generic "Active"
   - Use boolean display (✓/✗) for visual clarity
   - Add filtering by verification status

2. **Terms Acceptance Visibility**
   - Include `terms_accepted_at` in admin fieldsets and list display
   - Add date hierarchy for terms acceptance
   - Make field read-only (set automatically by system)

3. **Verification Token Admin**
   - Register `EmailVerificationToken` model in admin
   - Show token status, expiration, and usage information
   - Enable searching by user email/username
   - Support debugging verification workflows

4. **Enhanced Search and Filtering**
   - Add search by username and email
   - Filter by role, verification status, and terms acceptance
   - Date-based filtering for registration and verification

#### Email Verification Workflow

The current email verification system operates as follows:

1. **User Registration**
   - User account created with `is_active=False`
   - `EmailVerificationToken` generated with expiration
   - Verification email sent via `EmailService`

2. **Email Verification**
   - User clicks verification link
   - Token validated and marked as used
   - User `is_active` set to `True`
   - User can now log in

3. **Admin Visibility**
   - `is_active=False`: User has not verified email
   - `is_active=True`: User has verified email and can access platform
   - `terms_accepted_at`: Timestamp of terms acceptance during registration

#### Administrative Workflows

**Employer Approval Process** (Per REQ-ADMIN-001)
- Employers register and verify email (standard process)
- Additional approval workflow required before they can post opportunities
- Admin interface needed to review and approve/reject employer accounts

**User Account Management** (Per REQ-ADMIN-002)
- View all user accounts with clear verification status
- Deactivate accounts when necessary
- Monitor registration and verification patterns

**Platform Analytics** (Per REQ-ADMIN-003)
- Track user registration and verification rates
- Monitor email verification success/failure rates
- Identify and resolve verification issues

#### Security Considerations

Administrative functions require proper authentication and authorization (AC-SEC-007):
- Django admin requires staff privileges (`is_staff=True`)
- Superuser privileges (`is_superuser=True`) for sensitive operations
- Session security with proper timeout handling
- Audit trail for administrative actions

#### Technical Debt

The current admin configuration represents technical debt that should be addressed:
- **Priority High**: Email verification status clarity
- **Priority Medium**: Terms acceptance visibility
- **Priority Medium**: Verification token debugging interface
- **Priority Low**: Enhanced search and filtering capabilities

These improvements will support the administrative requirements outlined in the system requirements and ensure proper platform governance.