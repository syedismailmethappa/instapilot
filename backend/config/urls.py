from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from apps.accounts.views import health

api_v1 = [
    path("auth/", include("apps.accounts.urls")),
    path("organizations/", include("apps.organizations.urls")),
    path("billing/", include("apps.billing.urls")),
    path("instagram/", include("apps.instagram.urls")),
    path("webhooks/", include("apps.webhooks.urls")),
    path("conversations/", include("apps.conversations.urls")),
    path("ai/", include("apps.ai_engine.urls")),
    path("automation/", include("apps.automation.urls")),
    path("knowledge/", include("apps.knowledge_base.urls")),
    path("analytics/", include("apps.analytics.urls")),
    path("notifications/", include("apps.notifications.urls")),
    path("admin/", include("apps.platform_admin.urls")),
    path("audit/", include("apps.audit_logs.urls")),
]

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="docs"),
    path("api/v1/", include(api_v1)),
]
