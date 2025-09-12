#!/bin/bash

# Podman production environment runner for Talent Opportunity Hub
# This script pulls and runs the production image locally using Podman

set -e

echo "🚀 Starting Talent Opportunity Hub production environment with Podman..."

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

# Default configuration
DEFAULT_REGISTRY="ghcr.io"
DEFAULT_REPOSITORY="${GITHUB_REPOSITORY:-cair-mun/talent-opportunity-hub}"
DEFAULT_TAG="latest"

# Environment file for production settings
ENV_FILE=".env"

# Parse command line arguments
COMMAND=${1:-up}
IMAGE_TAG=${2:-$DEFAULT_TAG}
EXTRA_ARGS="${@:3}"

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

# Function to create environment file if it doesn't exist
create_env_file() {
    if [[ ! -f "$ENV_FILE" ]]; then
        print_status "Creating production environment file: $ENV_FILE"
        print_status "You can also copy from .env.prod.example as a starting point"
        cat > "$ENV_FILE" << EOF
# Production Environment Configuration
# Copy this file and customize for your production environment

# GitHub Container Registry
GITHUB_REPOSITORY=$DEFAULT_REPOSITORY

# Image Configuration
IMAGE_TAG=$IMAGE_TAG

# Database Configuration
DB_PASSWORD=changeme-secure-password
DB_DATA_PATH=./postgres-data
DJANGO_SECRET_KEY=change-me-to-a-secure-secret-key
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,your-domain.com

# Optional: Additional environment variables
# DJANGO_CSRF_TRUSTED_ORIGINS=https://your-domain.com
# EMAIL_HOST=smtp.gmail.com
# EMAIL_HOST_USER=your-email@gmail.com
# EMAIL_HOST_PASSWORD=your-app-password
# REDIS_URL=redis://redis:6379/0
EOF
        print_warning "Created $ENV_FILE with default values. Please review and update before production use!"
    fi
}

# Function to setup database directory
setup_db_directory() {
    local db_path="${DB_DATA_PATH:-./postgres-data}"
    
    if [[ ! -d "$db_path" ]]; then
        print_status "Creating database directory: $db_path"
        mkdir -p "$db_path"
        
        # Set proper permissions for PostgreSQL
        # Using :U flag in volume mount automatically handles ownership
        chmod 755 "$db_path"
        print_success "Database directory created: $db_path"
        print_status "Podman will automatically set proper ownership (:U flag)"
    else
        print_status "Using existing database directory: $db_path"
    fi
}

# Function to pull latest image
pull_image() {
    local repository="${1:-$DEFAULT_REPOSITORY}"
    local tag="${2:-$DEFAULT_TAG}"
    local image_url="${DEFAULT_REGISTRY}/${repository}:${tag}"
    
    print_status "Pulling production image: $image_url"
    
    if podman pull "$image_url"; then
        print_success "Successfully pulled $image_url"
        return 0
    else
        print_error "Failed to pull $image_url"
        print_warning "Make sure you're logged into the registry and the image exists"
        print_status "To login to GitHub Container Registry:"
        echo "  echo \$GITHUB_TOKEN | podman login ghcr.io -u USERNAME --password-stdin"
        return 1
    fi
}

# Function to cleanup on failure (not on successful completion)
cleanup_on_failure() {
    print_status "Cleaning up due to failure..."
    podman-compose -f podman-compose.prod.yml down 2>/dev/null || true
    exit 1
}

case $COMMAND in
    "pull")
        repository=${EXTRA_ARGS:-$DEFAULT_REPOSITORY}
        pull_image "$repository" "$IMAGE_TAG"
        ;;
        
    "up"|"start")
        create_env_file
        
        # Source environment file
        if [[ -f "$ENV_FILE" ]]; then
            print_status "Loading environment from $ENV_FILE"
            set -a
            source "$ENV_FILE"
            set +a
        fi
        
        # Setup database directory
        setup_db_directory
        
        # Pull the latest production image
        if pull_image "${GITHUB_REPOSITORY:-$DEFAULT_REPOSITORY}" "${IMAGE_TAG}"; then
            print_status "Starting production containers..."
            
            # Start the services
            podman-compose -f podman-compose.prod.yml up -d
            
            # Wait for PostgreSQL to be ready
            print_status "Waiting for PostgreSQL to be ready..."
            for i in {1..30}; do
                if podman-compose -f podman-compose.prod.yml exec postgres pg_isready -U produser -d talent_hub_prod >/dev/null 2>&1; then
                    print_success "PostgreSQL is ready!"
                    break
                fi
                echo -n "."
                sleep 2
            done
            echo
            
            # Run Django migrations
            print_status "Running Django migrations..."
            podman-compose -f podman-compose.prod.yml exec django uv run python manage.py migrate
            
            # Run health check
            print_status "Running health check..."
            for i in {1..10}; do
                if podman-compose -f podman-compose.prod.yml exec django curl -f http://localhost:${DJANGO_PORT:-8000}${URL_PREFIX:-}/health/ >/dev/null 2>&1; then
                    print_success "Application is healthy!"
                    break
                fi
                echo -n "."
                sleep 3
            done
            echo
            
            # Show service status
            print_success "Production environment is ready!"
            echo
            echo "📱 Services:"
            echo "  🌐 Django:      http://localhost:${DJANGO_PORT:-8000}"
            echo "  🗄️  PostgreSQL:  Internal network only"
            echo "  📊 Metrics:     http://localhost:${DJANGO_PORT:-8000}/metrics"
            echo "  🔴 Redis:       localhost:6379 (if enabled)"
            echo "  🔧 Nginx:       http://localhost (if enabled)"
            echo
            echo "📋 Useful commands:"
            echo "  ./scripts/podman-run-prod.sh logs      # View logs"
            echo "  ./scripts/podman-run-prod.sh shell     # Django shell"
            echo "  ./scripts/podman-run-prod.sh bash      # Container bash"
            echo "  ./scripts/podman-run-prod.sh down      # Stop services"
            echo "  ./scripts/podman-run-prod.sh pull      # Pull latest image"
            echo
            
            # Show initial logs and exit cleanly
            print_status "Showing recent logs..."
            podman-compose -f podman-compose.prod.yml logs --tail=20
            echo
            print_success "Production environment started successfully!"
            echo
            print_status "To follow logs: ./scripts/podman-run-prod.sh logs"
            print_status "To stop services: ./scripts/podman-run-prod.sh down"
        else
            print_error "Failed to pull production image. Cannot start services."
            cleanup_on_failure
        fi
        ;;
        
    "down"|"stop")
        print_status "Stopping production containers..."
        podman-compose -f podman-compose.prod.yml down
        print_success "Production environment stopped"
        ;;
        
    "restart")
        print_status "Restarting production containers..."
        podman-compose -f podman-compose.prod.yml restart
        print_success "Production environment restarted"
        ;;
        
    "logs")
        podman-compose -f podman-compose.prod.yml logs -f $EXTRA_ARGS
        ;;
        
    "shell")
        print_status "Opening Django shell..."
        podman-compose -f podman-compose.prod.yml exec django uv run python manage.py shell
        ;;
        
    "bash")
        print_status "Opening container bash..."
        podman-compose -f podman-compose.prod.yml exec django bash
        ;;
        
    "migrate")
        print_status "Running Django migrations..."
        podman-compose -f podman-compose.prod.yml exec django uv run python manage.py migrate
        print_success "Migrations completed"
        ;;
        
    "collectstatic")
        print_status "Collecting static files..."
        podman-compose -f podman-compose.prod.yml exec django uv run python manage.py collectstatic --noinput
        print_success "Static files collected"
        ;;
        
    "demo"|"populate")
        print_status "Creating demo accounts..."
        podman-compose -f podman-compose.prod.yml exec django uv run python manage.py populate_demo_data
        print_success "Demo accounts setup completed"
        ;;
        
    "health")
        print_status "Running application check..."
        if podman-compose -f podman-compose.prod.yml exec django curl -f http://localhost:${DJANGO_PORT:-8000}${URL_PREFIX:-}/health/ >/dev/null 2>&1; then
            print_success "Application is responding!"
        else
            print_error "Application check failed!"
            exit 1
        fi
        ;;
        
    "ps"|"status")
        print_status "Container status:"
        podman-compose -f podman-compose.prod.yml ps
        ;;
        
    "clean")
        print_status "Cleaning up production containers and volumes..."
        podman-compose -f podman-compose.prod.yml down -v
        print_status "Removing production images..."
        podman rmi "${DEFAULT_REGISTRY}/${DEFAULT_REPOSITORY}:${IMAGE_TAG}" 2>/dev/null || true
        podman system prune -f --volumes
        print_success "Cleanup completed"
        ;;
        
    "login")
        registry=${EXTRA_ARGS:-$DEFAULT_REGISTRY}
        print_status "Logging into container registry: $registry"
        echo "Please enter your username and token/password:"
        podman login "$registry"
        ;;
        
    "env")
        create_env_file
        print_status "Production environment file: $ENV_FILE"
        if [[ -f "$ENV_FILE" ]]; then
            echo "Current configuration:"
            cat "$ENV_FILE"
        fi
        ;;
        
    "help"|"-h"|"--help")
        echo "Talent Opportunity Hub - Production Environment"
        echo
        echo "Usage: $0 [command] [image_tag] [args...]"
        echo
        echo "Commands:"
        echo "  up, start         Pull and start production environment (default)"
        echo "  down, stop        Stop production environment"
        echo "  restart           Restart production environment"
        echo "  pull [repo]       Pull production image from registry"
        echo "  logs [service]    Show logs (follow mode)"
        echo "  shell             Open Django shell"
        echo "  bash              Open container bash shell"
        echo "  migrate           Run Django migrations"
        echo "  collectstatic     Collect static files"
        echo "  demo, populate    Create demo accounts for testing"
        echo "  health            Run health check"
        echo "  ps, status        Show container status"
        echo "  clean             Clean up containers, volumes, and images"
        echo "  login [registry]  Login to container registry"
        echo "  env               Create/show environment configuration"
        echo "  help              Show this help message"
        echo
        echo "Examples:"
        echo "  $0 up                              # Start with latest image"
        echo "  $0 up v1.2.3                      # Start with specific tag"
        echo "  $0 pull                            # Pull latest image"
        echo "  $0 pull v1.2.3                    # Pull specific tag"
        echo "  $0 logs django                     # Show Django service logs"
        echo "  $0 demo                            # Create demo accounts"
        echo "  $0 login ghcr.io                   # Login to GitHub registry"
        echo
        echo "Environment:"
        echo "  Edit '$ENV_FILE' to configure production settings"
        echo "  Set GITHUB_REPOSITORY to your repository name"
        ;;
        
    *)
        print_error "Unknown command: $COMMAND"
        print_status "Run '$0 help' for available commands"
        exit 1
        ;;
esac