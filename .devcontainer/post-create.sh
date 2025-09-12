#!/bin/bash

# Post-create script for VS Code Dev Container setup
sudo chown -R vscode:vscode /app

# Unset container's VIRTUAL_ENV to avoid uv warnings
unset VIRTUAL_ENV

echo "🚀 Setting up Talent Opportunity Hub development environment..."

# Ensure proper permissions
chown -R developer:root /app
chmod -R g+w /app

# Install/update Python dependencies
echo "📦 Installing Python dependencies..."
uv sync

# Set up pre-commit hooks (if we add them later)
# uv run pre-commit install

# Run initial Django setup
echo "🗄️ Setting up Django..."

# Wait for PostgreSQL to be ready
echo "⏳ Waiting for PostgreSQL to be ready..."
until PGPASSWORD=devpass psql -h postgres -U developer -d talent_hub_dev -c '\q'; do
  echo "PostgreSQL is unavailable - sleeping"
  sleep 1
done
echo "✅ PostgreSQL is ready!"

# Run Django migrations
echo "🔄 Running Django migrations..."
uv run python manage.py migrate

# Create superuser if it doesn't exist
echo "👤 Setting up Django superuser..."
uv run python manage.py shell -c "
from django.contrib.auth import get_user_model
User = get_user_model()
if not User.objects.filter(username='admin').exists():
    User.objects.create_superuser('admin', 'admin@example.com', 'admin')
    print('Superuser created: admin/admin')
else:
    print('Superuser already exists')
"

# Skip collectstatic in development - Django serves static files directly when DEBUG=True
echo "📂 Skipping collectstatic (not needed in development)"

# Populate demo data if management command exists
echo "🎭 Populating demo data..."
if uv run python manage.py help populate_demo_data &>/dev/null; then
    uv run python manage.py populate_demo_data
    echo "✅ Demo data populated"
else
    echo "ℹ️ Demo data command not available yet"
fi

# Set up command history persistence
mkdir -p /home/developer/commandhistory
echo 'export HISTFILE=/home/developer/commandhistory/.bash_history' >> /home/developer/.bashrc
echo 'export PROMPT_COMMAND="history -a; $PROMPT_COMMAND"' >> /home/developer/.bashrc

echo "✨ Development environment setup complete!"
echo ""
echo "🌐 You can now run the Django development server with:"
echo "   uv run python manage.py runserver 0.0.0.0:8000"
echo ""
echo "🔧 Admin panel: http://localhost:8000/admin/"
echo "   Username: admin"
echo "   Password: admin"
echo ""
echo "🗄️ Database: PostgreSQL at postgres:5432"
echo "   Database: talent_hub_dev"
echo "   Username: developer"
echo "   Password: devpass"