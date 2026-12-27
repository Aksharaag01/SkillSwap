from django.conf import settings
from django.db import models

from apps.core.models import BaseModel
from apps.core.validators import github_url, http_url


class Portfolio(BaseModel):
    class Visibility(models.TextChoices):
        PUBLIC = "PUBLIC", "Anyone with the link"
        STUDENTS = "STUDENTS", "Logged-in members"
        PRIVATE = "PRIVATE", "Only me"

    student = models.OneToOneField(
        "profiles.StudentProfile", on_delete=models.CASCADE, related_name="portfolio"
    )
    headline = models.CharField(max_length=140, blank=True)
    visibility = models.CharField(max_length=10, choices=Visibility.choices, default=Visibility.STUDENTS)
    show_feedback = models.BooleanField(default=True)
    show_sessions = models.BooleanField(default=True)
    show_reputation = models.BooleanField(default=True)

    def __str__(self):
        return f"Portfolio of {self.student_id}"


class PortfolioRepository(BaseModel):
    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name="repositories")
    name = models.CharField(max_length=120)
    url = models.URLField(validators=[github_url])
    description = models.CharField(max_length=400, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "portfolio repositories"
        constraints = [models.UniqueConstraint(fields=["portfolio", "url"], name="repository_unique")]

    def __str__(self):
        return self.name


class Achievement(BaseModel):
    class Status(models.TextChoices):
        SELF_REPORTED = "SELF_REPORTED", "Self-reported"
        PENDING = "PENDING", "Under review"
        VERIFIED = "VERIFIED", "Verified"
        REJECTED = "REJECTED", "Not verified"

    student = models.ForeignKey(
        "profiles.StudentProfile", on_delete=models.CASCADE, related_name="achievements"
    )
    title = models.CharField(max_length=160)
    issuer = models.CharField(max_length=160)
    achieved_on = models.DateField()
    proof_url = models.URLField(blank=True, validators=[http_url])
    status = models.CharField(max_length=14, choices=Status.choices, default=Status.SELF_REPORTED)
    decision_note = models.CharField(max_length=300, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-achieved_on"]
        indexes = [models.Index(fields=["status", "created_at"])]

    def __str__(self):
        return self.title
