from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q

from apps.core.models import BaseModel

rating = {"validators": [MinValueValidator(1), MaxValueValidator(5)]}


class Review(BaseModel):
    """Feedback after a completed session or project. Three questions, not one star."""

    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews_given"
    )
    reviewee = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews_received"
    )
    session = models.ForeignKey(
        "collaboration.LearningSession",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="reviews",
    )
    project = models.ForeignKey(
        "projects.Project", null=True, blank=True, on_delete=models.CASCADE, related_name="reviews"
    )
    reliability = models.PositiveSmallIntegerField(**rating)
    communication = models.PositiveSmallIntegerField(**rating)
    skill_quality = models.PositiveSmallIntegerField(**rating)
    comment = models.CharField(max_length=600, blank=True)
    hidden_at = models.DateTimeField(null=True, blank=True, help_text="Set by a moderator.")

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["reviewee", "-created_at"])]
        constraints = [
            models.UniqueConstraint(
                fields=["reviewer", "reviewee", "session"],
                condition=Q(session__isnull=False),
                name="review_once_per_session",
            ),
            models.UniqueConstraint(
                fields=["reviewer", "reviewee", "project"],
                condition=Q(project__isnull=False),
                name="review_once_per_project",
            ),
            models.CheckConstraint(
                condition=Q(session__isnull=False, project__isnull=True)
                | Q(session__isnull=True, project__isnull=False),
                name="review_one_context",
            ),
            models.CheckConstraint(condition=~Q(reviewer=F("reviewee")), name="review_not_self"),
        ]

    def __str__(self):
        return f"{self.reviewer_id} on {self.reviewee_id}"

    @property
    def average(self) -> float:
        return round((self.reliability + self.communication + self.skill_quality) / 3, 1)
