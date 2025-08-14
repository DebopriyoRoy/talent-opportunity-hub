# Talent Opportunity Hub
Connecting student talent with academic and industry projects, internships, and career opportunities

## Features

- **Student Registration**: Multi-step wizard with AI-assisted profile creation
- **Employer Registration**: Company verification and admin approval workflow
- **Project Management**: Employers can post projects with skill requirements
- **AI Matching**: Intelligent matching between students and projects
- **Admin Dashboard**: Platform management and employer approval system
- **Responsive Design**: Bootstrap 5 with HTMX for dynamic interactions

## Quick Start

### Prerequisites
- Python 3.12+
- uv (recommended Python package manager, though pip can also be used)

### Installation

1. Clone the repository:
```bash
git clone git@github.com:rgiffen/talent-opportunity-hub.git
cd talent-opportunity-hub
```

2. Install dependencies:
```bash
uv sync
```

3. Run migrations:
```bash
uv run python manage.py migrate
```

4. Populate demo data:
```bash
uv run python manage.py populate_demo_data
```

5. Create a superuser (optional):
```bash
uv run python manage.py createsuperuser
```

6. Start the development server:
```bash
uv run python manage.py runserver
```

Visit `http://127.0.0.1:8000` to access the platform.