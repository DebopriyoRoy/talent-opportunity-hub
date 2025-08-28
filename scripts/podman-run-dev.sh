#!/bin/bash

# Podman development environment runner for Talent Opportunity Hub
# This script sets up and runs the development environment using Podman

set -e

echo "🚀 Starting Talent Opportunity Hub development environment with Podman..."

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if podman-compose is installed
if ! command -v podman-compose &> /dev/null; then
    print_error "podman-compose is not installed. Please install it first:"
    echo "  pip install podman-compose"
    echo "  or"
    echo "  dnf install podman-compose  # On Fedora/RHEL"
    exit 1
fi

# Check if podman is running
if ! podman system connection list --quiet | grep -q "podman-machine-default\|unix:///run/user"; then
    print_warning "Podman may not be running. Starting podman machine if on macOS..."
    if [[ "$OSTYPE" == "darwin"* ]]; then
        podman machine start || print_warning "Could not start podman machine automatically"
    fi
fi

# Function to cleanup on exit
cleanup() {
    print_status "Cleaning up..."
    podman-compose down 2>/dev/null || true
}
trap cleanup EXIT

# Parse command line arguments
COMMAND=${1:-up}
EXTRA_ARGS="${@:2}"

case $COMMAND in
    "up"|"start")
        print_status "Starting development containers..."
        
        # Build images if they don't exist
        if ! podman image exists talent-opportunity-hub_django; then
            print_status "Building development image..."
            podman-compose -f podman-compose.dev.yml build
        fi
        
        # Start the services
        podman-compose -f podman-compose.dev.yml up -d
        
        # Wait for PostgreSQL to be ready
        print_status "Waiting for PostgreSQL to be ready..."
        for i in {1..30}; do
            if podman-compose -f podman-compose.dev.yml exec postgres pg_isready -U developer -d talent_hub_dev >/dev/null 2>&1; then
                print_success "PostgreSQL is ready!"
                break
            fi
            echo -n "."
            sleep 2
        done
        echo
        
        # Run Django migrations
        print_status "Running Django migrations..."
        podman-compose -f podman-compose.dev.yml exec django uv run python manage.py migrate
        
        # Create superuser if it doesn't exist
        print_status "Setting up Django superuser..."
        podman-compose -f podman-compose.dev.yml exec django uv run python manage.py shell -c "
from django.contrib.auth import get_user_model
User = get_user_model()
if not User.objects.filter(username='admin').exists():
    User.objects.create_superuser('admin', 'admin@example.com', 'admin')
    print('Superuser created: admin/admin')
else:
    print('Superuser already exists')
" || print_warning "Could not create superuser"
        
        # Show service status
        print_success "Development environment is ready!"
        echo
        echo "📱 Services:"
        echo "  🌐 Django:      http://localhost:8000"
        echo "  🗄️  PostgreSQL:  localhost:5432 (developer/devpass)"
        echo "  📧 MailHog:     http://localhost:8025 (email testing)"
        echo "  👤 Admin:       http://localhost:8000/admin/ (admin/admin)"
        echo
        echo "📋 Useful commands:"
        echo "  ./scripts/podman-run-dev.sh logs     # View logs"
        echo "  ./scripts/podman-run-dev.sh shell    # Django shell"
        echo "  ./scripts/podman-run-dev.sh bash     # Container bash"
        echo "  ./scripts/podman-run-dev.sh down     # Stop services"
        echo
        
        # Follow logs
        print_status "Following logs (Ctrl+C to stop)..."
        podman-compose -f podman-compose.dev.yml logs -f django
        ;;
        
    "down"|"stop")
        print_status "Stopping development containers..."
        podman-compose -f podman-compose.dev.yml down
        print_success "Development environment stopped"
        ;;
        
    "restart")
        print_status "Restarting development containers..."
        podman-compose -f podman-compose.dev.yml restart
        print_success "Development environment restarted"
        ;;
        
    "build")
        print_status "Building development images..."
        podman-compose -f podman-compose.dev.yml build $EXTRA_ARGS
        print_success "Build completed"
        ;;
        
    "logs")
        podman-compose -f podman-compose.dev.yml logs -f $EXTRA_ARGS
        ;;
        
    "shell")
        print_status "Opening Django shell..."
        podman-compose -f podman-compose.dev.yml exec django uv run python manage.py shell
        ;;
        
    "bash")
        print_status "Opening container bash..."
        podman-compose -f podman-compose.dev.yml exec django bash
        ;;
        
    "migrate")
        print_status "Running Django migrations..."
        podman-compose -f podman-compose.dev.yml exec django uv run python manage.py migrate
        print_success "Migrations completed"
        ;;
        
    "makemigrations")
        print_status "Creating Django migrations..."
        podman-compose -f podman-compose.dev.yml exec django uv run python manage.py makemigrations $EXTRA_ARGS
        ;;
        
    "collectstatic")
        print_status "Collecting static files..."
        podman-compose -f podman-compose.dev.yml exec django uv run python manage.py collectstatic --noinput
        print_success "Static files collected"
        ;;
        
    "test")
        print_status "Running tests..."
        podman-compose -f podman-compose.dev.yml exec django uv run python manage.py test $EXTRA_ARGS
        ;;
        
    "lint")
        print_status "Running code linting..."
        podman-compose -f podman-compose.dev.yml exec django uv run ruff check .
        ;;
        
    "format")
        print_status "Formatting code..."
        podman-compose -f podman-compose.dev.yml exec django uv run ruff format .
        ;;
        
    "ps"|"status")
        print_status "Container status:"
        podman-compose -f podman-compose.dev.yml ps
        ;;
        
    "clean")
        print_status "Cleaning up containers and volumes..."
        podman-compose -f podman-compose.dev.yml down -v
        podman system prune -f --volumes
        print_success "Cleanup completed"
        ;;
        
    "help"|"-h"|"--help")
        echo "Talent Opportunity Hub - Development Environment"
        echo
        echo "Usage: $0 [command] [args...]"
        echo
        echo "Commands:"
        echo "  up, start         Start development environment (default)"
        echo "  down, stop        Stop development environment"
        echo "  restart           Restart development environment"
        echo "  build             Build development images"
        echo "  logs [service]    Show logs (follow mode)"
        echo "  shell             Open Django shell"
        echo "  bash              Open container bash shell"
        echo "  migrate           Run Django migrations"
        echo "  makemigrations    Create Django migrations"
        echo "  collectstatic     Collect static files"
        echo "  test [args]       Run Django tests"
        echo "  lint              Run code linting with Ruff"
        echo "  format            Format code with Ruff"
        echo "  ps, status        Show container status"
        echo "  clean             Clean up containers and volumes"
        echo "  help              Show this help message"
        echo
        echo "Examples:"
        echo "  $0 up                    # Start development environment"
        echo "  $0 logs django           # Show Django service logs"
        echo "  $0 test core.tests       # Run specific tests"
        echo "  $0 shell                 # Open Django shell"
        ;;
        
    *)
        print_error "Unknown command: $COMMAND"
        print_status "Run '$0 help' for available commands"
        exit 1
        ;;
esac