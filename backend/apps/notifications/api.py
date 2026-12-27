from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import generics, serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from . import services
from .models import Notification
from .serializers import NotificationSerializer

UnreadCount = inline_serializer("UnreadCount", {"unread_count": serializers.IntegerField()})


class NotificationListView(generics.ListAPIView):
    serializer_class = NotificationSerializer
    queryset = Notification.objects.none()

    def get_queryset(self):
        queryset = Notification.objects.filter(user=self.request.user)
        if self.request.query_params.get("unread") == "true":
            queryset = queryset.filter(read_at__isnull=True)
        return queryset


class UnreadCountView(APIView):
    @extend_schema(responses=UnreadCount)
    def get(self, request):
        return Response({"unread_count": services.unread_count(request.user)})


class NotificationReadView(APIView):
    @extend_schema(request=None, responses=UnreadCount)
    def post(self, request, pk):
        get_object_or_404(Notification, pk=pk, user=request.user)
        services.mark_read(request.user, pk=pk)
        return Response({"unread_count": services.unread_count(request.user)})


class NotificationReadAllView(APIView):
    @extend_schema(request=None, responses=UnreadCount)
    def post(self, request):
        services.mark_read(request.user)
        return Response({"unread_count": 0})
