from django.conf import settings
from django.contrib.postgres.fields import ArrayField
from django.db import models
from django.db.models import Exists, F, OuterRef, Q, Subquery
from django.db.models.functions import Coalesce, Lower

from apps.core.models import BaseModel
from apps.core.validators import http_url


class Proficiency(models.IntegerChoices):
    BEGINNER = 1, "Beginner"
    INTERMEDIATE = 2, "Intermediate"
    ADVANCED = 3, "Advanced"
    EXPERT = 4, "Expert"


class SkillCategory(BaseModel):
    name = models.CharField(max_length=80, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "skill categories"

    def __str__(self):
        return self.name


class Skill(BaseModel):
    category = models.ForeignKey(SkillCategory, on_delete=models.PROTECT, related_name="skills")
    name = models.CharField(max_length=80)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                name="skill_name_unique_ci",
                violation_error_message="This skill already exists.",
            ),
        ]

    def __str__(self):
        return self.name


class StudentSkillQuerySet(models.QuerySet):
    def with_trust(self):
        """Annotate the recorded proof behind each skill. See StudentSkill.labels."""
        from apps.projects.models import Contribution, Project

        endorsements = (
            SkillEndorsement.objects.filter(student_skill=OuterRef("pk"))
            .order_by()
            .values("student_skill")
            .annotate(n=models.Count("pk"))
            .values("n")
        )
        evidence = (
            Contribution.objects.filter(
                author=OuterRef("student__user"),
                skills=OuterRef("skill"),
                confirmed_at__isnull=False,
                project__status=Project.Status.COMPLETED,
                project__hidden_at__isnull=True,
            )
            .order_by()
            .values("author")
            .annotate(n=models.Count("project", distinct=True))
            .values("n")
        )
        return self.annotate(
            endorsement_count=Coalesce(Subquery(endorsements), 0),
            assessment_passed=Exists(
                AssessmentAttempt.objects.filter(
                    student=OuterRef("student"), skill=OuterRef("skill"), passed=True
                )
            ),
            evidence_count=Coalesce(Subquery(evidence), 0),
        )


class TrustLabel(models.TextChoices):
    SELF_REPORTED = "SELF_REPORTED", "Self-reported"
    PEER_ENDORSED = "PEER_ENDORSED", "Peer-endorsed"
    ASSESSMENT_VERIFIED = "ASSESSMENT_VERIFIED", "Assessment-verified"
    EVIDENCE_BACKED = "EVIDENCE_BACKED", "Evidence-backed"


class StudentSkill(BaseModel):
    class Kind(models.TextChoices):
        OFFERED = "OFFERED", "Can teach"
        WANTED = "WANTED", "Wants to learn"

    student = models.ForeignKey("profiles.StudentProfile", on_delete=models.CASCADE, related_name="skills")
    skill = models.ForeignKey(Skill, on_delete=models.PROTECT, related_name="student_skills")
    kind = models.CharField(max_length=8, choices=Kind.choices)
    proficiency = models.PositiveSmallIntegerField(
        choices=Proficiency.choices, help_text="Current level when offered, target level when wanted."
    )
    description = models.CharField(max_length=400, blank=True)
    evidence_url = models.URLField(blank=True, validators=[http_url])

    class Meta:
        ordering = ["-proficiency", "skill__name"]
        constraints = [
            models.UniqueConstraint(fields=["student", "skill", "kind"], name="student_skill_unique"),
        ]
        indexes = [models.Index(fields=["skill", "kind", "proficiency"])]

    objects = StudentSkillQuerySet.as_manager()

    def __str__(self):
        return f"{self.student_id} {self.kind} {self.skill_id}"

    @property
    def labels(self) -> list[str]:
        """Trust labels earned so far. Needs a queryset built with with_trust()."""
        if self.kind == self.Kind.WANTED:
            return []
        earned = []
        if self.evidence_count:
            earned.append(TrustLabel.EVIDENCE_BACKED)
        if self.assessment_passed:
            earned.append(TrustLabel.ASSESSMENT_VERIFIED)
        if self.endorsement_count:
            earned.append(TrustLabel.PEER_ENDORSED)
        return earned or [TrustLabel.SELF_REPORTED]


class SkillEndorsement(BaseModel):
    """Created only through a review, so the endorser has worked with the student."""

    student_skill = models.ForeignKey(StudentSkill, on_delete=models.CASCADE, related_name="endorsements")
    endorser = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="endorsements_given"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["student_skill", "endorser"], name="endorsement_unique"),
        ]

    def __str__(self):
        return f"{self.endorser_id} endorses {self.student_skill_id}"


class AssessmentQuestion(BaseModel):
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name="questions")
    prompt = models.TextField()
    options = ArrayField(models.CharField(max_length=300), size=6)
    correct_option = models.PositiveSmallIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["skill", "prompt"], name="question_unique"),
            models.CheckConstraint(
                condition=Q(correct_option__lt=F("options__len")), name="question_answer_in_range"
            ),
        ]

    def __str__(self):
        return self.prompt[:60]


class AssessmentAttempt(BaseModel):
    student = models.ForeignKey(
        "profiles.StudentProfile", on_delete=models.CASCADE, related_name="assessment_attempts"
    )
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name="attempts")
    question_ids = ArrayField(models.UUIDField())
    expires_at = models.DateTimeField()
    submitted_at = models.DateTimeField(null=True, blank=True)
    score = models.PositiveSmallIntegerField(null=True, blank=True, help_text="Percentage")
    passed = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["student", "skill", "-created_at"])]

    def __str__(self):
        return f"{self.student_id} {self.skill_id} {self.score}"
