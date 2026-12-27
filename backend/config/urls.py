from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from apps.core.api import HealthView

v1 = [
    path("auth/", include("apps.accounts.urls")),
    path("", include("apps.institutions.urls")),
    path("", include("apps.profiles.urls")),
    path("", include("apps.skills.urls")),
    path("", include("apps.discovery.urls")),
    path("", include("apps.matching.urls")),
    path("", include("apps.collaboration.urls")),
    path("", include("apps.projects.urls")),
    path("", include("apps.messaging.urls")),
    path("", include("apps.portfolios.urls")),
    path("", include("apps.reputation.urls")),
    path("", include("apps.notifications.urls")),
    path("", include("apps.opportunities.urls")),
    path("", include("apps.moderation.urls")),
    path("admin/", include("apps.analytics.urls")),
    path("admin/", include("apps.moderation.admin_urls")),
]

urlpatterns = [
    path("api/health/", HealthView.as_view(), name="health"),
    path("api/v1/", include(v1)),
]

if settings.DEBUG:
    urlpatterns += [
        path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
        path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="docs"),
    ]
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
