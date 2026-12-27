from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.core.models import BaseModel


class Report(BaseModel):
    class Target(models.TextChoices):
        USER = "USER", "Profile"
        PROJECT = "PROJECT", "Project"
        MESSAGE = "MESSAGE", "Message"
        REVIEW = "REVIEW", "Feedback"

    class Reason(models.TextChoices):
        SPAM = "SPAM", "Spam"
        HARASSMENT = "HARASSMENT", "Harassment"
        FAKE = "FAKE", "Fake profile or claim"
        INAPPROPRIATE = "INAPPROPRIATE", "Inappropriate content"
        OTHER = "OTHER", "Something else"

    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        ACTIONED = "ACTIONED", "Action taken"
        DISMISSED = "DISMISSED", "Dismissed"

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reports_made"
    )
    reported_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reports_received"
    )
    target_type = models.CharField(max_length=10, choices=Target.choices)
    target_id = models.UUIDField()
    # Copy of the reported text, so evidence survives an edit or deletion.
    snapshot = models.TextField(blank=True)
    reason = models.CharField(max_length=14, choices=Reason.choices)
    details = models.CharField(max_length=1000, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN)
    resolution_note = models.CharField(max_length=500, blank=True)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "-created_at"])]
        constraints = [
            models.UniqueConstraint(
                fields=["reporter", "target_type", "target_id"],
                condition=Q(status="OPEN"),
                name="report_one_open_per_target",
            )
        ]

    def __str__(self):
        return f"{self.reason} on {self.reported_user_id}"


class AuditLog(BaseModel):
    """Append-only history of administrative actions."""

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="audit_entries"
    )
    action = models.CharField(max_length=60)
    target_type = models.CharField(max_length=40)
    target_id = models.CharField(max_length=60)
    target_label = models.CharField(max_length=200, blank=True)
    details = models.JSONField(default=dict)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["-created_at"])]

    def __str__(self):
        return f"{self.action} {self.target_type}"


class PlatformSettings(models.Model):
    """One row, id 1."""

    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    registration_open = models.BooleanField(default=True)
    announcement = models.CharField(max_length=300, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(id=1), name="platform_settings_single_row")]

    def __str__(self):
        return "Platform settings"

    @classmethod
    def load(cls):
        return cls.objects.get_or_create(pk=1)[0]
