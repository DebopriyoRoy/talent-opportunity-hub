# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Common Development Commands

### Package Management and Environment
```bash
# Install dependencies and sync environment
uv sync

# Activate virtual environment (if not using uv commands)
source .venv/bin/activate  # Linux/macOS
.venv\Scripts\activate     # Windows
```

### Django Development
```bash
# Run development server
uv run python manage.py runserver

# Database migrations
uv run python manage.py makemigrations
uv run python manage.py migrate

# Django shell and admin
uv run python manage.py shell
uv run python manage.py createsuperuser

# Populate demo data (custom command)
uv run python manage.py populate_demo_data

# Django system checks
uv run python manage.py check
uv run python manage.py check --deploy
```

### Testing and Quality Assurance
```bash
# Run all tests
uv run python manage.py test

# Code linting and formatting with Ruff
uv run ruff check              # Check for issues
uv run ruff check --fix        # Auto-fix issues
uv run ruff format             # Format code

# Type checking with MyPy
uv run mypy .                  # Check entire project
uv run mypy core/              # Check specific module
uv run mypy --strict core/     # Strict checking

# Complete quality check pipeline (run before commits)
uv run ruff check --fix && uv run ruff format && uv run mypy . && uv run python manage.py test
```

## Project Architecture

### Django Application Structure
This is a Django 5.2+ project using Python 3.12+ with the following app organization:

- **`config/`**: Django configuration (settings, URLs, WSGI/ASGI)
- **`core/`**: Business logic and models - handles matching algorithms, data models, and core functionality
- **`api/`**: REST API endpoints for external integrations
- **`web/`**: Web interface with templates, views, and static files (Bootstrap 5 + htmx)
- **`utils/`**: Shared utilities and helper functions

### Key Features
- AI-powered student-employer matching system
- Multi-step registration with profile completion tracking
- Admin approval workflow for employers
- Bootstrap 5 responsive UI with htmx for dynamic interactions
- Comprehensive type hints using Python 3.12+ syntax

### Data Models and Business Logic
The core business logic revolves around:
- Student profiles with skills, academic info, and preferences
- Employer profiles with company verification
- Project/opportunity postings with skill requirements
- AI matching algorithm in `core/matching.py` (when implemented)
- Admin approval and moderation workflows

## Code Quality Standards

### Type Hints (Required)
This project uses comprehensive type hints with modern Python 3.12+ syntax:

```python
# Use modern built-in types
def process_data(items: list[dict[str, Any]]) -> dict[str, int]:
    pass

# Modern generic function syntax
def create_matcher[T](data: dict[str, T]) -> Callable[[str], T]:
    pass

# Django-specific patterns
def student_dashboard(request: HttpRequest) -> HttpResponse:
    return render(request, 'template.html')

# Handling Django User authentication
from typing import cast
def my_view(request: HttpRequest) -> HttpResponse:
    auth_user = cast(User, request.user)
    if request.user.is_authenticated:
        name = auth_user.first_name  # Safe after cast
```

### Ruff Configuration
Project uses Ruff for linting and formatting with these key rules:
- Line length: 88 characters (Black style)
- Enabled: pycodestyle (E/W), pyflakes (F), isort (I), flake8-bugbear (B), flake8-django (DJ)
- Excludes: migrations, node_modules, .venv, __pycache__

### Quality Gates
- All code must pass `ruff check` and `ruff format`
- Type checking with `mypy` required (90%+ coverage target)
- Django tests must pass
- Core business logic: 90%+ test coverage target

## Development Workflow

### Code Style Guidelines
- Follow PEP 8 and Django style guide
- Use modern Python 3.12+ type hints for all new code
- Leverage htmx for dynamic UI interactions
- Bootstrap 5 for responsive design
- Clear, descriptive commit messages following conventional commits

### Testing Strategy
- Unit tests for models and business logic (`core/tests.py`)
- Integration tests for API endpoints (`api/tests.py`) 
- Web interface tests (`web/tests.py`)
- Test factories using Factory Boy for realistic test data
- In-memory database for fast test execution

### Pre-commit Checklist
Before committing, always run:
1. `uv run ruff check --fix` - Fix linting issues
2. `uv run ruff format` - Format code 
3. `uv run mypy .` - Validate types
4. `uv run python manage.py test` - Run tests

## Key Technical Decisions

### Package Management
- Uses `uv` as the primary package manager (fast, reliable)
- Dependencies defined in `pyproject.toml`
- Virtual environment automatically managed by uv

### Database
- SQLite for development (default)
- PostgreSQL for production (as specified in requirements)
- Django ORM with proper model relationships

### Frontend Stack
- Server-side rendering with Django templates
- Bootstrap 5 for UI components and responsive design
- htmx for dynamic content updates without full JavaScript framework
- Minimal custom JavaScript, leveraging htmx capabilities

### Security and Compliance
- HTTPS required for production
- MUN email verification for student accounts
- Admin approval required for employers
- WCAG 2.1 AA accessibility compliance
- PIPEDA compliance for Canadian privacy laws

## Project Context

This is the **Talent Opportunity Hub** - a platform connecting Memorial University of Newfoundland students with academic and industry opportunities. The system features:

- Student registration with comprehensive profile creation
- Employer verification and approval workflow  
- AI-powered matching between students and opportunities
- Admin dashboard for platform management
- Focus on internships, co-op programs, research projects, and career opportunities

Target users include MUN students, local/remote employers, and university administrators managing the platform.