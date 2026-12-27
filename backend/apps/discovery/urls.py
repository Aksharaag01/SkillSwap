from django.urls import path

from . import api

urlpatterns = [
    path("students/", api.StudentListView.as_view()),
    path("students/sections/", api.StudentSectionsView.as_view()),
    path("students/<slug:handle>/", api.StudentDetailView.as_view()),
]
