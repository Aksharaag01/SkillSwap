from django.urls import path

from . import api

urlpatterns = [
    path("reviews/", api.ReviewListView.as_view()),
    path("reviews/pending/", api.PendingReviewsView.as_view()),
    path("reputation/", api.ReputationView.as_view()),
]
