# Multi-stage Containerfile for Talent Opportunity Hub
# Compatible with Podman, VS Code Dev Containers, and OpenShift

# Base stage - shared dependencies
FROM registry.access.redhat.com/ubi9/python-312:latest AS base

# Set working directory
WORKDIR /app

# Install system dependencies and uv (shared across stages)
USER 0
RUN dnf update -y && \
    dnf install -y --allowerasing \
        postgresql-devel \
        gcc \
        python3-devel \
        curl \
    && dnf clean all

# Install uv for fast Python package management (system-wide)
RUN curl -LsSf https://astral.sh/uv/install.sh | sh && \
    cp /opt/app-root/src/.local/bin/uv* /usr/local/bin/
ENV PATH="/usr/local/bin:$PATH"

# Development stage
FROM base AS development

# Install additional development tools
USER 0
RUN dnf install -y --allowerasing \
        git \
        vim \
        postgresql \
    && dnf clean all

# Create non-root user for development
RUN if id -u 1001 >/dev/null 2>&1; then \
        # If UID 1001 exists, rename it to developer
        existing_user=$(id -nu 1001) && \
        if [ "$existing_user" != "developer" ]; then \
            usermod -l developer -d /home/developer -m "$existing_user" 2>/dev/null || true; \
        fi; \
    else \
        # Create new developer user
        useradd -m -u 1001 -g 0 developer; \
    fi && \
    # Ensure developer user has the right home and shell
    usermod -d /home/developer -s /bin/bash developer 2>/dev/null || true && \
    chown -R 1001:0 /app && \
    chmod -R g+w /app
USER 1001

# Ensure uv is in PATH for non-root user
ENV PATH="/usr/local/bin:$PATH"

# Copy dependency files
COPY --chown=1001:0 pyproject.toml uv.lock ./

# Install Python dependencies (including dev dependencies)
RUN uv sync --frozen

# Copy application code
COPY --chown=1001:0 . .

# Set environment variables for development
ENV PYTHONPATH=/app \
    DJANGO_SETTINGS_MODULE=config.settings \
    PYTHONUNBUFFERED=1 \
    DJANGO_DEBUG=1 \
    PORT=8000

# Expose Django development server port (configurable)
EXPOSE $PORT

# Development command (uses PORT environment variable)
CMD ["sh", "-c", "uv run python manage.py runserver 0.0.0.0:${PORT}"]

# Production stage
FROM base AS production

# Create non-root user for production
USER 0
RUN if id -u 1001 >/dev/null 2>&1; then \
        # If UID 1001 exists, rename it to appuser
        existing_user=$(id -nu 1001) && \
        if [ "$existing_user" != "appuser" ]; then \
            usermod -l appuser -d /home/appuser -m "$existing_user" 2>/dev/null || true; \
        fi; \
    else \
        # Create new appuser
        useradd -m -u 1001 -g 0 appuser; \
    fi && \
    # Ensure appuser has the right home and shell
    usermod -d /home/appuser -s /bin/bash appuser 2>/dev/null || true && \
    chown -R 1001:0 /app && \
    chmod -R g+w /app
USER 1001

# Ensure uv is in PATH for non-root user
ENV PATH="/usr/local/bin:$PATH"

# Copy dependency files
COPY --chown=1001:0 pyproject.toml uv.lock ./

# Install Python dependencies (production only, no dev dependencies)
RUN uv sync --frozen --no-dev

# Copy application code
COPY --chown=1001:0 . .

# Create logs directory for file logging
RUN mkdir -p /app/logs && chown 1001:0 /app/logs

# Collect static files
RUN uv run python manage.py collectstatic --noinput --settings=config.settings-prod

# Set production environment variables
ENV PYTHONPATH=/app \
    DJANGO_SETTINGS_MODULE=config.settings-prod \
    PYTHONUNBUFFERED=1 \
    DJANGO_DEBUG=0 \
    PORT=8000

# Expose application port (configurable)
EXPOSE $PORT

# Health check (commented out until /health/ endpoint is implemented)
# HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
#   CMD curl -f http://localhost:$PORT/health/ || exit 1

# Production command using Gunicorn (uses PORT environment variable)
CMD ["sh", "-c", "uv run gunicorn --bind 0.0.0.0:${PORT} --workers 3 --timeout 60 config.wsgi:application"]