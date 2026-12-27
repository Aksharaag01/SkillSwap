from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class Conversation(BaseModel):
    # "<smaller user id>:<larger user id>". Makes a one-to-one conversation unique.
    direct_key = models.CharField(max_length=80, unique=True, null=True, blank=True)
    last_message_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["-last_message_at"])]

    def __str__(self):
        return str(self.id)

    @staticmethod
    def key_for(a, b) -> str:
        return ":".join(sorted([str(a.pk), str(b.pk)]))


class ConversationMember(BaseModel):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="members")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="conversation_memberships"
    )
    last_read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["conversation", "user"], name="conversation_member_unique")
        ]

    def __str__(self):
        return f"{self.user_id} in {self.conversation_id}"


class Message(BaseModel):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="messages")
    body = models.TextField(max_length=settings.MESSAGE_MAX_LENGTH)
    removed_at = models.DateTimeField(null=True, blank=True, help_text="Set by a moderator.")

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["conversation", "-created_at"])]

    def __str__(self):
        return f"{self.sender_id} at {self.created_at}"
