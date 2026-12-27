from django.urls import path

from .api import DashboardView, MetricsView

urlpatterns = [path("dashboard/", DashboardView.as_view()), path("metrics/", MetricsView.as_view())]
