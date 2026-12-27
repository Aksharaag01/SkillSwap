from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Greatest, Least

from apps.core.models import BaseModel
from apps.core.validators import http_url


class CollaborationRequest(BaseModel):
    class Kind(models.TextChoices):
        LEARN = "LEARN", "Learn from you"
        SWAP = "SWAP", "Swap skills"
        TEAM_UP = "TEAM_UP", "Team up"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        ACCEPTED = "ACCEPTED", "Accepted"
        REJECTED = "REJECTED", "Rejected"
        CANCELLED = "CANCELLED", "Cancelled"

    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="requests_sent"
    )
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="requests_received"
    )
    kind = models.CharField(max_length=10, choices=Kind.choices)
    skill = models.ForeignKey(
        "skills.Skill",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        help_text="What the sender wants to learn.",
    )
    offered_skill = models.ForeignKey(
        "skills.Skill",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        help_text="What the sender offers in return.",
    )
    message = models.CharField(max_length=500, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    responded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["recipient", "status", "-created_at"]),
            models.Index(fields=["sender", "status", "-created_at"]),
        ]
        constraints = [
            models.UniqueConstraint(
                Least("sender", "recipient"),
                Greatest("sender", "recipient"),
                condition=Q(status="PENDING"),
                name="request_one_pending_per_pair",
            ),
            models.CheckConstraint(condition=~Q(sender=F("recipient")), name="request_not_self"),
        ]

    def __str__(self):
        return f"{self.sender_id} to {self.recipient_id}: {self.status}"


class LearningSession(BaseModel):
    class Status(models.TextChoices):
        PROPOSED = "PROPOSED", "Waiting for a reply"
        ACCEPTED = "ACCEPTED", "Scheduled"
        REJECTED = "REJECTED", "Declined"
        CANCELLED = "CANCELLED", "Cancelled"
        COMPLETED = "COMPLETED", "Completed"

    class Mode(models.TextChoices):
        ONLINE = "ONLINE", "Online"
        IN_PERSON = "IN_PERSON", "In person"

    organizer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sessions_organized"
    )
    partner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sessions_joined"
    )
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="+",
        help_text="Empty when both people teach each other.",
    )
    skill = models.ForeignKey("skills.Skill", on_delete=models.PROTECT, related_name="sessions")
    topic = models.CharField(max_length=160)
    agenda = models.CharField(max_length=1000, blank=True)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    mode = models.CharField(max_length=10, choices=Mode.choices, default=Mode.ONLINE)
    meeting_url = models.URLField(blank=True, validators=[http_url])
    location = models.CharField(max_length=160, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PROPOSED)
    awaiting_response_from = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE, related_name="+"
    )
    organizer_confirmed_at = models.DateTimeField(null=True, blank=True)
    partner_confirmed_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    reminder_sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["starts_at"]
        indexes = [
            models.Index(fields=["organizer", "status", "starts_at"]),
            models.Index(fields=["partner", "status", "starts_at"]),
            models.Index(fields=["status", "completed_at"]),
        ]
        constraints = [
            models.CheckConstraint(condition=Q(ends_at__gt=F("starts_at")), name="session_valid_range"),
            models.CheckConstraint(condition=~Q(organizer=F("partner")), name="session_not_self"),
        ]

    def __str__(self):
        return f"{self.topic} ({self.status})"

    @classmethod
    def involving(cls, user):
        return cls.objects.filter(Q(organizer=user) | Q(partner=user))

    def other(self, user):
        return self.partner if user.pk == self.organizer_id else self.organizer
