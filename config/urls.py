"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import URLPattern, URLResolver, include, path

from core.views import health_check
from web.views import (
    RegisterLoginView,
    RegisterLogoutView,
    StudentPasswordChangeDoneView,
    StudentPasswordChangeView,
    StudentPasswordResetCompleteView,
    StudentPasswordResetConfirmView,
    StudentPasswordResetDoneView,
    StudentPasswordResetView,
)

# Define base URL patterns
base_urlpatterns: list[URLPattern | URLResolver] = [
    path("admin/", admin.site.urls),
    path("health/", health_check, name="health_check"),
    # Unified login route (canonical)
    path("login/", RegisterLoginView.as_view(), name="login"),
    # Keep accounts/login working as an alias (no separate name)
    path("accounts/login/", RegisterLoginView.as_view()),
    # Custom logout with message, before including default auth URLs
    path("accounts/logout/", RegisterLogoutView.as_view(), name="logout"),
    # Built-in auth views (password reset, etc.)
    path("accounts/", include("django.contrib.auth.urls")),
    # Password reset flow (top-level paths)
    path(
        "password-reset/", StudentPasswordResetView.as_view(), name="web_password_reset"
    ),
    path(
        "password-reset/done/",
        StudentPasswordResetDoneView.as_view(),
        name="web_password_reset_done",
    ),
    path(
        "reset/<uidb64>/<token>/",
        StudentPasswordResetConfirmView.as_view(),
        name="web_password_reset_confirm",
    ),
    path(
        "reset/done/",
        StudentPasswordResetCompleteView.as_view(),
        name="web_password_reset_complete",
    ),
    # Password change (authenticated)
    path(
        "account/password-change/",
        StudentPasswordChangeView.as_view(),
        name="web_password_change",
    ),
    path(
        "account/password-change/done/",
        StudentPasswordChangeDoneView.as_view(),
        name="web_password_change_done",
    ),
    # Include web URLs with namespace so `{% url 'web:...' %}` works
    path("", include(("web.urls", "web"), namespace="web")),
    path("", include("django_prometheus.urls")),  # Prometheus metrics at /metrics
]

# Apply URL prefix if configured
urlpatterns: list[URLPattern | URLResolver]
if hasattr(settings, "URL_PREFIX") and settings.URL_PREFIX:
    # Strip leading slash for path() - it expects relative paths
    prefix = settings.URL_PREFIX.lstrip("/")
    urlpatterns = [
        path(f"{prefix}/", include(base_urlpatterns)),
    ]
else:
    urlpatterns = base_urlpatterns

# Serve media files during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
