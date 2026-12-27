from django.urls import path

from . import api

urlpatterns = [
    path("institutions/", api.InstitutionListView.as_view()),
    path("departments/", api.DepartmentListView.as_view()),
]
