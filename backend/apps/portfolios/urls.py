from django.urls import include, path
from rest_framework.routers import SimpleRouter

from . import api

router = SimpleRouter()
router.register("portfolio/repositories", api.RepositoryViewSet)
router.register("portfolio/achievements", api.AchievementViewSet)

urlpatterns = [
    path("portfolio/", api.PortfolioSettingsView.as_view()),
    path("portfolios/<slug:handle>/", api.PortfolioView.as_view()),
    path("", include(router.urls)),
]
