from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path

from .views import api_docs, demo_bootstrap, demo_console


def health(_request):
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("", demo_console, name="demo-console"),
    path("docs/", api_docs, name="api-docs"),
    path("admin/", admin.site.urls),
    path("health/", health),
    path("v1/", include("apps.tenants.urls")),
    path("v1/", include("apps.accounts.urls")),
    path("v1/", include("apps.media.urls")),
    path("v1/", include("apps.catalog.urls")),
    path("v1/", include("apps.avatars.urls")),
    path("v1/", include("apps.virtual_tryon.urls")),
]

if settings.DEBUG:
    urlpatterns += [path("demo/bootstrap/", demo_bootstrap, name="demo-bootstrap")]
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
