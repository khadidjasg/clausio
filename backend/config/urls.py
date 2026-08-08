from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="docs"),
    path("api/auth/", include("apps.accounts.urls")),
    path("api/clients/", include("apps.clients.urls")),
    path("api/deposits/", include("apps.deposits.urls")),
    path("api/specs/", include("apps.specs.urls")),
    path("api/editor/", include("apps.editor.urls")),
    path("api/integrations/", include("apps.integrations.urls")),
    path("api/billing/", include("apps.billing.urls")),
    path("api/activity/", include("apps.activity.urls")),
    path("api/settings/", include("apps.settings.urls")),
]

# DEBUG: Django serves media files directly from MEDIA_ROOT.
# Production: use a proper web server or object storage (S3, etc.).
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
