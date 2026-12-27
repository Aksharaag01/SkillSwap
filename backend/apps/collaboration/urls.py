from django.urls import path

from . import api

urlpatterns = [
    path("connections/", api.ConnectionListView.as_view()),
    path("requests/", api.RequestListView.as_view()),
    *[
        path(f"requests/<uuid:pk>/{action}/", api.RequestActionView.as_view(verb=action))
        for action in ("accept", "reject", "cancel")
    ],
    path("sessions/", api.SessionListView.as_view()),
    path("sessions/<uuid:pk>/reschedule/", api.SessionRescheduleView.as_view()),
    *[
        path(f"sessions/<uuid:pk>/{action}/", api.SessionActionView.as_view(verb=action))
        for action in ("accept", "reject", "cancel", "confirm")
    ],
]
