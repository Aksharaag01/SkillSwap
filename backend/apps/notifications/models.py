from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.core.models import BaseModel


class Notification(BaseModel):
    class Kind(models.TextChoices):
        REQUEST_RECEIVED = "REQUEST_RECEIVED", "New collaboration request"
        REQUEST_ACCEPTED = "REQUEST_ACCEPTED", "Request accepted"
        REQUEST_REJECTED = "REQUEST_REJECTED", "Request declined"
        PROJECT_INVITE = "PROJECT_INVITE", "Project invitation"
        PROJECT_JOIN_REQUEST = "PROJECT_JOIN_REQUEST", "Request to join a project"
        PROJECT_UPDATE = "PROJECT_UPDATE", "Project update"
        MILESTONE_UPDATE = "MILESTONE_UPDATE", "Milestone update"
        MESSAGE = "MESSAGE", "New message"
        SESSION_PROPOSED = "SESSION_PROPOSED", "Session proposed"
        SESSION_UPDATE = "SESSION_UPDATE", "Session update"
        SESSION_REMINDER = "SESSION_REMINDER", "Session reminder"
        REVIEW_RECEIVED = "REVIEW_RECEIVED", "New feedback"
        VERIFICATION = "VERIFICATION", "Verification result"
        SYSTEM = "SYSTEM", "SkillSwap"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    kind = models.CharField(max_length=24, choices=Kind.choices)
    title = models.CharField(max_length=200)
    body = models.CharField(max_length=300, blank=True)
    link = models.CharField(max_length=200, blank=True, help_text="Path inside the app.")
    # Notifications with the same key are merged while unread, such as messages in one chat.
    group_key = models.CharField(max_length=120, blank=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "-created_at"]),
            models.Index(fields=["user"], condition=Q(read_at__isnull=True), name="notification_unread_idx"),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "group_key"],
                condition=Q(read_at__isnull=True) & ~Q(group_key=""),
                name="notification_group_unread",
            )
        ]

    def __str__(self):
        return self.title
