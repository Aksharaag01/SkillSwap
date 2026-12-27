from django.conf import settings
from django.db import models

from apps.core.models import BaseModel
from apps.core.validators import http_url


class Company(BaseModel):
    name = models.CharField(max_length=160, unique=True)
    website = models.URLField(blank=True, validators=[http_url])
    description = models.CharField(max_length=1000, blank=True)
    # For the future company portal. Platform admins manage companies in V1.
    owner = models.OneToOneField(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="company"
    )

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "companies"

    def __str__(self):
        return self.name


class Opportunity(BaseModel):
    class Kind(models.TextChoices):
        INTERNSHIP = "INTERNSHIP", "Internship"
        PROJECT = "PROJECT", "Project"
        CHALLENGE = "CHALLENGE", "Challenge"

    class Mode(models.TextChoices):
        ONLINE = "ONLINE", "Remote"
        IN_PERSON = "IN_PERSON", "On site"
        FLEXIBLE = "FLEXIBLE", "Hybrid"

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="opportunities")
    title = models.CharField(max_length=160)
    description = models.TextField(max_length=5000)
    kind = models.CharField(max_length=12, choices=Kind.choices)
    mode = models.CharField(max_length=12, choices=Mode.choices, default=Mode.ONLINE)
    location = models.CharField(max_length=120, blank=True)
    skills = models.ManyToManyField("skills.Skill", related_name="opportunities")
    apply_url = models.URLField(validators=[http_url])
    closes_on = models.DateField()
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ["closes_on"]
        verbose_name_plural = "opportunities"
        indexes = [models.Index(fields=["is_published", "closes_on"])]

    def __str__(self):
        return self.title
