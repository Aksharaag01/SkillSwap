from django.urls import include, path
from rest_framework.routers import SimpleRouter

from . import api

router = SimpleRouter()
router.register("institutions", api.InstitutionViewSet)
router.register("skills", api.SkillViewSet)
router.register("companies", api.CompanyViewSet)
router.register("opportunities", api.OpportunityViewSet)

urlpatterns = [
    path("users/", api.UserListView.as_view()),
    path("users/<uuid:pk>/", api.UserDetailView.as_view()),
    path("reports/", api.ReportListView.as_view()),
    path("reports/<uuid:pk>/resolve/", api.ReportResolveView.as_view()),
    path("verifications/", api.VerificationListView.as_view()),
    path("verifications/<uuid:pk>/document/", api.VerificationDocumentView.as_view()),
    path("verifications/<uuid:pk>/decide/", api.VerificationDecideView.as_view()),
    path("achievements/", api.AchievementListView.as_view()),
    path("achievements/<uuid:pk>/decide/", api.AchievementDecideView.as_view()),
    path("suspicious/", api.SuspiciousView.as_view()),
    path("audit-log/", api.AuditLogView.as_view()),
    path("settings/", api.PlatformSettingsView.as_view()),
    path("", include(router.urls)),
]
