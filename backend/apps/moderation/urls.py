from django.urls import path

from . import api

urlpatterns = [
    path("settings/public/", api.PublicSettingsView.as_view()),
    path("reports/", api.ReportCreateView.as_view()),
]
