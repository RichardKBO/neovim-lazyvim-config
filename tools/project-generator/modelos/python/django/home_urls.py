from django.contrib import admin
from django.http import HttpRequest, JsonResponse
from django.urls import path


def hello(request: HttpRequest) -> JsonResponse:
    return JsonResponse({"message": "Hello, world!"})


urlpatterns = [
    path("", hello),
    path("admin/", admin.site.urls),
]
