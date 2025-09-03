# Django Enterprise Template Guide

This guide documents how to create and use a reusable Django enterprise template based on the Talent Opportunity Hub project's proven architecture and tooling setup.

## Table of Contents

1. [Overview](#overview)
2. [Template Approaches Comparison](#template-approaches-comparison)
3. [Django's Built-in Template System](#djangos-built-in-template-system)
4. [Creating the Template](#creating-the-template)
5. [Using the Template](#using-the-template)
6. [Complete Developer Workflow](#complete-developer-workflow)
7. [Template Maintenance](#template-maintenance)
8. [Best Practices](#best-practices)

## Overview

The Talent Opportunity Hub project has established an excellent foundation with modern Django development practices:

- **Python 3.12+** with comprehensive type hints
- **Django 5.2+** with production-ready configuration
- **uv** for fast, reliable dependency management
- **Ruff + MyPy** for code quality and type checking
- **Bootstrap 5 + htmx** for responsive, dynamic UI
- **Container-native development** with Podman/Docker
- **VS Code DevContainer** setup
- **Comprehensive testing** with pytest
- **Production deployment** configuration

This foundation can serve as a template for other Django projects, providing a 90% head start on project setup.

## Template Approaches Comparison

### One-Time Generation Templates

| Approach | Pros | Cons | Update Strategy |
|----------|------|------|----------------|
| **Django startproject** | Built-in, simple, no dependencies | Limited variables, no logic | Manual cherry-picking |
| **Cookiecutter** | Flexible, interactive, popular | Extra tool, no updates | Manual port changes |
| **GitHub Template** | Simple, integrated | No variable processing | Manual customization |

### Continuous Update Approaches

| Approach | Pros | Cons | Best For |
|----------|------|------|----------|
| **Git Upstream** | Can pull updates | Merge conflicts | Configuration files |
| **Git Subtree** | Selective updates | Complex workflows | Shared components |
| **Package-based** | Clean updates | More setup | Reusable code |
| **Docker Base Images** | Easy updates | Limited scope | Runtime environment |

### Recommendation

**Start with Django templates for simplicity, then evolve:**
1. **Phase 1**: Django template for project scaffolding
2. **Phase 2**: Shared packages for common utilities
3. **Phase 3**: Docker base images for runtime consistency

## Django's Built-in Template System

### How It Works

Django processes template files during `startproject` by replacing special variables and copying the entire directory structure.

### Available Template Variables

```python
{{ project_name }}      # Name passed to startproject
{{ project_directory }} # Directory name for the project  
{{ secret_key }}        # Auto-generated SECRET_KEY
{{ docs_version }}      # Django documentation version
{{ django_version }}    # Django version number
```

### File Processing

Django automatically processes these extensions as templates:
- `.py` - Python files
- `.txt` - Text files  
- `.html` - HTML files
- `.md` - Markdown files

Additional extensions can be specified with `--extension` flag.

### Usage Syntax

```bash
django-admin startproject \
    --template=https://github.com/user/template/archive/main.zip \
    --extension=py,toml,yml,md,env,txt \
    --name=Dockerfile,Containerfile,.gitignore \
    project_name
```

## Creating the Template

### Step 1: Prepare Template Repository

```bash
# 1. Create new repository for template
git clone https://github.com/you/talent-opportunity-hub
mv talent-opportunity-hub django-enterprise-template
cd django-enterprise-template

# 2. Clean up project-specific content
rm -rf .git
git init
```

### Step 2: Template Directory Structure

Create the following structure:

```
django-enterprise-template/
├── README_TEMPLATE.md              # Template usage instructions
├── SETUP.md                       # Post-generation setup guide
├── {{ project_name }}/            # Django project directory (uses variable!)
│   ├── __init__.py
│   ├── settings/
│   │   ├── __init__.py
│   │   ├── base.py               # With template variables
│   │   ├── dev.py
│   │   └── prod.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── apps/
│   ├── __init__.py
│   ├── core/                     # Generic core app
│   │   ├── __init__.py
│   │   ├── models.py            # BaseModel, TimestampedModel
│   │   ├── views.py             # Common views
│   │   ├── admin.py
│   │   ├── apps.py
│   │   ├── tests.py
│   │   └── migrations/
│   ├── api/                     # API structure
│   │   ├── __init__.py
│   │   ├── serializers.py
│   │   ├── views.py
│   │   ├── urls.py
│   │   └── tests.py
│   └── web/                     # Web interface
│       ├── __init__.py
│       ├── views.py
│       ├── urls.py
│       ├── forms.py
│       └── tests.py
├── requirements/
│   ├── base.txt
│   ├── dev.txt
│   └── prod.txt
├── static/
│   └── css/
├── templates/
│   ├── base.html
│   └── components/
├── .devcontainer/
│   └── devcontainer.json
├── .vscode/
│   └── settings.json
├── .github/
│   └── workflows/
├── pyproject.toml              # With {{ project_name }}
├── Dockerfile
├── Containerfile
├── docker-compose.yml          # With template variables
├── podman-compose.dev.yml
├── podman-compose.prod.yml
├── .env.example
├── .env.dev.example
├── .gitignore
├── CLAUDE.md                   # Development guidelines
├── manage.py
└── ruff.toml
```

### Step 3: Replace Project-Specific Values

#### In `settings/base.py`:

```python
"""
Django settings for {{ project_name }} project.
Generated from django-enterprise-template.
"""

import os
from pathlib import Path
from decouple import config

# Build paths
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Security
SECRET_KEY = '{{ secret_key }}'
DEBUG = config('DEBUG', default=False, cast=bool)
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1', cast=lambda v: [s.strip() for s in v.split(',')])

# Application definition
DJANGO_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
]

THIRD_PARTY_APPS = [
    'crispy_forms',
    'crispy_bootstrap5',
]

LOCAL_APPS = [
    'apps.core',
    'apps.api',
    'apps.web',
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

# Database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': config('DATABASE_NAME', default='{{ project_name }}_db'),
        'USER': config('DATABASE_USER', default='{{ project_name }}_user'),
        'PASSWORD': config('DATABASE_PASSWORD', default='password'),
        'HOST': config('DATABASE_HOST', default='localhost'),
        'PORT': config('DATABASE_PORT', default='5432'),
    }
}

# Internationalization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'  # Change to your timezone
USE_I18N = True
USE_TZ = True

# Project-specific settings
PROJECT_NAME = '{{ project_name }}'
PROJECT_VERSION = '0.1.0'
```

#### In `pyproject.toml`:

```toml
[project]
name = "{{ project_name }}"
version = "0.1.0"
description = "{{ project_name }} Django application"
authors = [
    {name = "Your Name", email = "your.email@example.com"},
]
requires-python = ">=3.12"
dependencies = [
    "Django>=5.2,<6.0",
    "python-decouple>=3.8",
    "psycopg2-binary>=2.9",
    "whitenoise>=6.0",
    "django-crispy-forms>=2.0",
    "crispy-bootstrap5>=0.7",
    "gunicorn>=21.0",
]

[project.optional-dependencies]
dev = [
    "ruff>=0.1.0",
    "mypy>=1.7",
    "django-stubs>=4.2",
    "pytest>=7.4",
    "pytest-django>=4.7",
    "factory-boy>=3.3",
    "coverage>=7.3",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.ruff]
target-version = "py312"
line-length = 88

[tool.ruff.lint]
select = ["E", "F", "W", "I", "B", "DJ"]
ignore = ["E501"]

[tool.mypy]
python_version = "3.12"
plugins = ["mypy_django_plugin.main"]
strict = true

[tool.django-stubs]
django_settings_module = "{{ project_name }}.settings.dev"

[tool.pytest.ini_options]
DJANGO_SETTINGS_MODULE = "{{ project_name }}.settings.dev"
addopts = "--reuse-db --nomigrations"
```

#### In `docker-compose.yml`:

```yaml
services:
  web:
    build: .
    container_name: {{ project_name }}_web
    ports:
      - "8000:8000"
    environment:
      - DEBUG=1
      - DATABASE_NAME={{ project_name }}_db
      - DATABASE_USER={{ project_name }}_user
      - DATABASE_PASSWORD=devpassword
      - DATABASE_HOST=db
    depends_on:
      - db
    volumes:
      - .:/app
      - {{ project_name }}_media:/app/media

  db:
    image: postgres:16-alpine
    container_name: {{ project_name }}_db
    environment:
      - POSTGRES_DB={{ project_name }}_db
      - POSTGRES_USER={{ project_name }}_user
      - POSTGRES_PASSWORD=devpassword
    volumes:
      - {{ project_name }}_postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

volumes:
  {{ project_name }}_postgres_data:
  {{ project_name }}_media:
```

#### In `.env.example`:

```env
# Django Settings
DEBUG=True
SECRET_KEY=your-secret-key-here
ALLOWED_HOSTS=localhost,127.0.0.1

# Database
DATABASE_NAME={{ project_name }}_db
DATABASE_USER={{ project_name }}_user
DATABASE_PASSWORD=your-db-password
DATABASE_HOST=localhost
DATABASE_PORT=5432

# Email (development)
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend

# Project specific
PROJECT_NAME={{ project_name }}
```

### Step 4: Create Template Documentation

#### `README_TEMPLATE.md`:

```markdown
# Django Enterprise Template

This template provides a modern Django project foundation with enterprise-grade tooling and best practices.

## Features

- **Python 3.12+** with comprehensive type hints
- **Django 5.2+** with production-ready configuration  
- **uv** for fast dependency management
- **Ruff + MyPy** for code quality
- **Bootstrap 5 + htmx** for dynamic UI
- **Container development** with DevContainers
- **Comprehensive testing** with pytest
- **Production deployment** ready

## Quick Start

```bash
# Create new project
django-admin startproject \
    --template=https://github.com/yourusername/django-enterprise-template/archive/main.zip \
    --extension=py,toml,yml,md,env,txt \
    --name=Dockerfile,Containerfile,.gitignore \
    my_project

cd my_project

# Setup development
uv sync
uv run python manage.py migrate
uv run python manage.py createsuperuser
uv run python manage.py runserver
```

## What You Get

- Modern Django project structure
- Pre-configured development tools
- Docker development environment
- VS Code integration
- Testing framework
- CI/CD workflows
- Production deployment config
```

#### `SETUP.md`:

```markdown
# Post-Generation Setup

After creating your project with the Django template, complete these customizations:

## Required Customizations

1. **Update project settings**:
   - [ ] Change `TIME_ZONE` in `settings/base.py`
   - [ ] Update project description in `pyproject.toml`
   - [ ] Set your email in `pyproject.toml` authors

2. **Environment configuration**:
   - [ ] Copy `.env.example` to `.env`
   - [ ] Set your database credentials
   - [ ] Generate a new SECRET_KEY for production

3. **Container configuration**:
   - [ ] Update container registry URLs in compose files
   - [ ] Customize container names if needed

4. **Repository setup**:
   ```bash
   git init
   git add .
   git commit -m "Initial commit from django-enterprise-template"
   git remote add origin https://github.com/yourusername/your-project
   git push -u origin main
   ```

## Development Environment

```bash
# Install dependencies
uv sync

# Run migrations
uv run python manage.py migrate

# Create superuser
uv run python manage.py createsuperuser

# Start development server
uv run python manage.py runserver
```

## Quality Checks

Before committing, run:

```bash
uv run ruff check --fix
uv run ruff format  
uv run mypy .
uv run python manage.py test
```

## Next Steps

- Review `CLAUDE.md` for development guidelines
- Customize the `apps/core` app for your domain
- Add your specific Django apps
- Configure production settings in `settings/prod.py`
- Set up CI/CD workflows
```

### Step 5: Push Template to Repository

```bash
git add .
git commit -m "Initial Django enterprise template"
git push origin main

# Tag a release
git tag -a v1.0.0 -m "Django Enterprise Template v1.0.0"
git push origin v1.0.0
```

## Using the Template

### Basic Usage

```bash
# Create new project from template
django-admin startproject \
    --template=https://github.com/yourusername/django-enterprise-template/archive/main.zip \
    --extension=py,toml,yml,md,env,txt \
    --name=Dockerfile,Containerfile,.gitignore \
    employee_portal

cd employee_portal
```

### What Happens During Generation

1. **Django downloads** the template ZIP
2. **Creates project directory** named `employee_portal`
3. **Processes template files** replacing variables:
   - `{{ project_name }}` → `employee_portal`
   - `{{ secret_key }}` → auto-generated key
   - `{{ django_version }}` → current Django version
4. **Copies all files** with substitutions applied
5. **Ready to use** - no git history from template

### Advanced Usage Options

```bash
# With custom file processing
django-admin startproject \
    --template=/path/to/local/template \
    --extension=py,toml,yml,md,env,txt,json \
    --name=Dockerfile,Containerfile,.gitignore,LICENSE \
    my_project

# From specific release
django-admin startproject \
    --template=https://github.com/user/template/archive/v1.0.0.zip \
    --extension=py,toml,yml,md,env \
    my_project
```

## Complete Developer Workflow

### 1. Project Creation

```bash
# Developer creates new project
django-admin startproject \
    --template=https://github.com/you/django-enterprise-template/archive/main.zip \
    --extension=py,toml,yml,md,env,txt \
    --name=Dockerfile,Containerfile,.gitignore \
    inventory_system

cd inventory_system
```

### 2. Initial Customization

```bash
# Copy environment file
cp .env.example .env

# Edit project-specific settings
vim inventory_system/settings/base.py
# Change TIME_ZONE = 'America/Toronto'

# Update project metadata
vim pyproject.toml
# Update description, author email
```

### 3. Repository Initialization

```bash
# Initialize git
git init
git add .
git commit -m "Initial project from django-enterprise-template"

# Create GitHub repo and push
gh repo create inventory-system --private
git remote add origin https://github.com/company/inventory-system
git push -u origin main
```

### 4. Development Environment Setup

```bash
# Install dependencies
uv sync

# Run initial migrations
uv run python manage.py migrate

# Create superuser
uv run python manage.py createsuperuser

# Start development server
uv run python manage.py runserver
# Project running at http://127.0.0.1:8000
```

### 5. Project-Specific Development

```bash
# Add project-specific apps
uv run python manage.py startapp inventory
uv run python manage.py startapp suppliers
uv run python manage.py startapp reports

# Customize the generic core app
mv apps/core apps/products
# Update INSTALLED_APPS, imports, etc.

# Add specific dependencies
uv add django-rest-framework
uv add celery redis django-extensions

# Run quality checks before commits
uv run ruff check --fix && uv run ruff format && uv run mypy . && uv run python manage.py test
```

### 6. Production Deployment

The template includes production-ready configuration:

```bash
# Production container build
docker build -t inventory-system:latest .

# Deploy with production compose
docker-compose -f podman-compose.prod.yml up -d

# Run production migrations
docker exec inventory_system_web python manage.py migrate

# Collect static files
docker exec inventory_system_web python manage.py collectstatic --noinput
```

## Template Maintenance

### Versioning Strategy

```bash
# Tag template releases
git tag -a v1.0.0 -m "Initial release"
git tag -a v1.1.0 -m "Add htmx integration"
git tag -a v2.0.0 -m "Django 5.3 compatibility"

# Users can reference specific versions
django-admin startproject \
    --template=https://github.com/you/template/archive/v1.1.0.zip \
    project_name
```

### Update Process

1. **Improve template** with new features/fixes
2. **Test template generation** with sample project
3. **Tag new release** with semantic versioning
4. **Update documentation** with changelog
5. **Notify users** of updates (no automatic updates)

### Supporting Multiple Django Versions

```bash
# Create branches for different Django versions
git checkout -b django-4.2-lts
# Modify for Django 4.2 compatibility
git tag -a v1.0.0-django4.2 -m "Django 4.2 LTS support"

git checkout main
# Keep main branch on latest Django
```

### Documentation Updates

Maintain these files in the template:
- `README_TEMPLATE.md` - Usage instructions
- `SETUP.md` - Post-generation steps
- `CHANGELOG.md` - Version history
- `CLAUDE.md` - Development guidelines

## Best Practices

### Template Design

1. **Keep it generic**: Avoid business-specific logic
2. **Use Django variables**: Leverage `{{ project_name }}`, etc.
3. **Comprehensive documentation**: Clear setup instructions
4. **Version your releases**: Use semantic versioning
5. **Test generation**: Verify template works with sample projects

### File Organization

1. **Separate concerns**: Config vs apps vs static files
2. **Clear naming**: Use descriptive directory names
3. **Template markers**: Comment sections for customization
4. **Flexible structure**: Easy to remove unused parts

### Variable Usage

```python
# Good: Using Django template variables
PROJECT_NAME = '{{ project_name }}'
DATABASE_NAME = '{{ project_name }}_db'

# Better: Using variables with fallbacks
TIME_ZONE = 'UTC'  # TODO: Customize for your timezone
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'  # Change for production

# Best: Clear customization points
# CUSTOMIZE: Set your project timezone
TIME_ZONE = 'UTC'

# CUSTOMIZE: Configure your email backend for production
EMAIL_BACKEND = config(
    'EMAIL_BACKEND', 
    default='django.core.mail.backends.console.EmailBackend'
)
```

### Post-Generation Scripts

Consider providing setup scripts for complex customizations:

```python
# setup.py - Optional post-generation script
import os
import subprocess

def setup_project():
    project_name = input("Project name: ")
    timezone = input("Timezone (default: UTC): ") or "UTC"
    author_email = input("Author email: ")
    
    # Replace custom placeholders
    replace_in_file('settings/base.py', 'UTC', timezone)
    replace_in_file('pyproject.toml', 'your.email@example.com', author_email)
    
    # Initialize git
    subprocess.run(['git', 'init'])
    subprocess.run(['git', 'add', '.'])
    subprocess.run(['git', 'commit', '-m', 'Initial commit from template'])
    
    print(f"Project {project_name} set up successfully!")
    print("Next steps:")
    print("1. uv sync")
    print("2. uv run python manage.py migrate")
    print("3. uv run python manage.py createsuperuser")

if __name__ == "__main__":
    setup_project()
```

### Quality Assurance

Before releasing template updates:

1. **Generate test project**: Verify template works
2. **Run quality checks**: Ensure code passes all checks
3. **Test containers**: Verify Docker setup works
4. **Check documentation**: Ensure instructions are current
5. **Version compatibility**: Test with target Django version

This comprehensive approach provides a solid foundation for Django projects while maintaining flexibility for customization and growth.