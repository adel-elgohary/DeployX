"""Root URL configuration for the Readit app."""

from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def health(request):
    """Liveness/readiness probe used by Kubernetes and the Jenkins smoke test."""
    return JsonResponse({"status": "ok", "app": "readit"})


urlpatterns = [
    path("healthz/", health, name="healthz"),
    path("health/", health, name="health"),
    path("admin/", admin.site.urls),
    path("", include("forum.urls")),
]
