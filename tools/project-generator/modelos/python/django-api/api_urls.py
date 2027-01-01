from django.urls import path

from api_views import health

urlpatterns = [
    path("api/health/", health, name="api-health"),
]
