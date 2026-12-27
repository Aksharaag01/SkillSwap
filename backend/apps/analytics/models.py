from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class ActivityDay(BaseModel):
    """One row per user per active day. Source for active users and retention."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="activity_days")
    date = models.DateField()

    class Meta:
        indexes = [models.Index(fields=["date"])]
        constraints = [models.UniqueConstraint(fields=["user", "date"], name="activity_day_unique")]

    def __str__(self):
        return f"{self.user_id} {self.date}"
