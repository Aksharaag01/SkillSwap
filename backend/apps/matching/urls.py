from django.urls import path

from . import api

urlpatterns = [
    path("matches/learning/", api.LearningMatchView.as_view()),
    path("matches/opportunities/", api.OpportunityMatchView.as_view()),
]
