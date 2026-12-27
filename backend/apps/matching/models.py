from django.db import models
from django.db.models import F, Q

from apps.core.models import BaseModel


class Match(BaseModel):
    """A learning match: `candidate` can teach something `student` wants.

    This table is a cache written only by matching.services. The score depends on the
    direction, so a pair can have two rows.
    """

    student = models.ForeignKey("profiles.StudentProfile", on_delete=models.CASCADE, related_name="matches")
    candidate = models.ForeignKey(
        "profiles.StudentProfile", on_delete=models.CASCADE, related_name="matched_by"
    )
    score = models.DecimalField(max_digits=5, decimal_places=1)
    skill_score = models.DecimalField(max_digits=5, decimal_places=1)
    goal_score = models.DecimalField(max_digits=5, decimal_places=1)
    availability_score = models.DecimalField(max_digits=5, decimal_places=1)
    preference_score = models.DecimalField(max_digits=5, decimal_places=1)
    is_reciprocal = models.BooleanField(default=False)
    reasons = models.JSONField(default=list)

    class Meta:
        verbose_name_plural = "matches"
        indexes = [models.Index(fields=["student", "-score"])]
        constraints = [
            models.UniqueConstraint(fields=["student", "candidate"], name="match_unique"),
            models.CheckConstraint(condition=~Q(student=F("candidate")), name="match_not_self"),
            models.CheckConstraint(condition=Q(score__gte=0, score__lte=100), name="match_score_range"),
        ]

    def __str__(self):
        return f"{self.student_id} to {self.candidate_id}: {self.score}"
