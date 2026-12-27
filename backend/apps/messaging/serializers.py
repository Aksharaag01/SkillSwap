from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.accounts.models import User
from apps.accounts.serializers import PersonSerializer

from .models import Conversation, Message


class MessageSerializer(serializers.ModelSerializer):
    """All values are plain strings, so the result can also be sent over the WebSocket."""

    body = serializers.SerializerMethodField()
    is_removed = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = ["id", "conversation", "sender", "body", "is_removed", "created_at"]
        read_only_fields = fields

    def to_representation(self, message):
        data = super().to_representation(message)
        return {**data, **{key: str(data[key]) for key in ("id", "conversation", "sender")}}

    def get_body(self, message) -> str:
        return "" if message.removed_at else message.body

    def get_is_removed(self, message) -> bool:
        return bool(message.removed_at)


class ConversationSerializer(serializers.ModelSerializer):
    """Pass context["user"] and context["last_messages"]."""

    other = serializers.SerializerMethodField()
    other_last_read_at = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()
    unread = serializers.IntegerField(read_only=True)

    class Meta:
        model = Conversation
        fields = ["id", "other", "other_last_read_at", "last_message", "unread", "last_message_at"]
        read_only_fields = fields

    def _other(self, conversation):
        me = self.context["user"].pk
        return next((m for m in conversation.members.all() if m.user_id != me), None)

    @extend_schema_field(PersonSerializer(allow_null=True))
    def get_other(self, conversation):
        member = self._other(conversation)
        return PersonSerializer(member.user).data if member else None

    @extend_schema_field(serializers.DateTimeField(allow_null=True))
    def get_other_last_read_at(self, conversation):
        member = self._other(conversation)
        return member.last_read_at if member else None

    @extend_schema_field(MessageSerializer(allow_null=True))
    def get_last_message(self, conversation):
        message = self.context["last_messages"].get(conversation.pk)
        return MessageSerializer(message).data if message else None


class OpenConversationSerializer(serializers.Serializer):
    user_id = serializers.PrimaryKeyRelatedField(source="user", queryset=User.objects.filter(is_active=True))


class MessageCreateSerializer(serializers.Serializer):
    body = serializers.CharField(max_length=4000)
