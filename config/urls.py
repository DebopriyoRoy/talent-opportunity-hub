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

from django.contrib import admin
from django.urls import include, path

from core.views import health_check
from web.views import RegisterLoginView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("health/", health_check, name="health_check"),
    # Override login to use custom form with clearer inactive message
    path("accounts/login/", RegisterLoginView.as_view(), name="login"),
    # Built-in auth views (logout, password reset, etc.)
    path("accounts/", include("django.contrib.auth.urls")),
    # Include web URLs with namespace so `{% url 'web:...' %}` works
    path("", include(("web.urls", "web"), namespace="web")),
    path("", include("django_prometheus.urls")),  # Prometheus metrics at /metrics
]
