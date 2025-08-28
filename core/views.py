"""
Core views for the Talent Opportunity Hub application.
"""

from django.db import connection
from django.http import JsonResponse


def health_check(request):
    """Simple health check endpoint for container monitoring."""
    try:
        # Test database connection
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")

        return JsonResponse({"status": "healthy", "database": "connected"})
    except Exception as e:
        return JsonResponse(
            {"status": "unhealthy", "database": "disconnected", "error": str(e)},
            status=503,
        )
