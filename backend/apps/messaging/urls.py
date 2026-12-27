from django.urls import path

from . import api

urlpatterns = [
    path("conversations/", api.ConversationListView.as_view()),
    path("conversations/unread-count/", api.UnreadMessagesView.as_view()),
    path("conversations/<uuid:pk>/", api.ConversationDetailView.as_view()),
    path("conversations/<uuid:pk>/messages/", api.MessageListView.as_view()),
    path("conversations/<uuid:pk>/read/", api.ConversationReadView.as_view()),
]
