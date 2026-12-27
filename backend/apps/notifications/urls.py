from django.urls import path

from . import api

urlpatterns = [
    path("notifications/", api.NotificationListView.as_view()),
    path("notifications/unread-count/", api.UnreadCountView.as_view()),
    path("notifications/read-all/", api.NotificationReadAllView.as_view()),
    path("notifications/<uuid:pk>/read/", api.NotificationReadView.as_view()),
]
