from django.http import Http404
from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import generics, pagination, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.http import validated
from apps.core.permissions import IsVerifiedStudent

from . import services
from .models import Conversation, ConversationMember, Message
from .serializers import (
    ConversationSerializer,
    MessageCreateSerializer,
    MessageSerializer,
    OpenConversationSerializer,
)


class ConversationBaseView(APIView):
    permission_classes = [IsVerifiedStudent]

    def handle_exception(self, exc):
        if isinstance(exc, ConversationMember.DoesNotExist):
            exc = Http404()
        return super().handle_exception(exc)

    def output(self, conversations):
        conversations = list(conversations)
        context = {"user": self.request.user, "last_messages": services.last_messages(conversations)}
        return ConversationSerializer(conversations, many=True, context=context).data


class ConversationListView(ConversationBaseView, generics.ListAPIView):
    serializer_class = ConversationSerializer
    queryset = Conversation.objects.none()

    def list(self, request, *args, **kwargs):
        page = self.paginate_queryset(services.conversations(request.user))
        return self.get_paginated_response(self.output(page))

    @extend_schema(request=OpenConversationSerializer, responses=ConversationSerializer)
    def post(self, request):
        """Open the conversation with a person, creating it if needed."""
        other = validated(OpenConversationSerializer, request)["user"]
        conversation = services.open_direct(request.user, other)
        return Response(self.output(services.conversations(request.user).filter(pk=conversation.pk))[0])


class ConversationDetailView(ConversationBaseView):
    @extend_schema(responses=ConversationSerializer)
    def get(self, request, pk):
        services.membership(request.user, pk)
        return Response(self.output(services.conversations(request.user).filter(pk=pk))[0])


class MessagePagination(pagination.CursorPagination):
    """Cursor pages do not shift when new messages arrive. Newest first."""

    page_size = 30
    ordering = "-created_at"

    def get_paginated_response(self, data):
        cursor = self.encode_position() if self.has_next else None
        return Response({"results": data, "next_cursor": cursor})

    def encode_position(self):
        from urllib.parse import parse_qs, urlsplit

        return parse_qs(urlsplit(self.get_next_link()).query)[self.cursor_query_param][0]

    def get_paginated_response_schema(self, schema):
        return {
            "type": "object",
            "properties": {"results": schema, "next_cursor": {"type": "string", "nullable": True}},
        }


@extend_schema(parameters=[OpenApiParameter("cursor", str)])
class MessageListView(ConversationBaseView, generics.ListAPIView):
    queryset = Message.objects.none()
    serializer_class = MessageSerializer
    pagination_class = MessagePagination

    def get_queryset(self):
        services.membership(self.request.user, self.kwargs["pk"])
        return Message.objects.filter(conversation=self.kwargs["pk"])

    @extend_schema(request=MessageCreateSerializer, responses={201: MessageSerializer})
    def post(self, request, pk):
        message = services.send_message(request.user, pk, validated(MessageCreateSerializer, request)["body"])
        return Response(MessageSerializer(message).data, status=status.HTTP_201_CREATED)


class ConversationReadView(ConversationBaseView):
    @extend_schema(request=None, responses={204: None})
    def post(self, request, pk):
        services.mark_read(request.user, pk)
        return Response(status=status.HTTP_204_NO_CONTENT)


class UnreadMessagesView(ConversationBaseView):
    @extend_schema(responses=inline_serializer("UnreadMessages", {"unread": serializers.IntegerField()}))
    def get(self, request):
        return Response({"unread": services.unread_total(request.user)})
