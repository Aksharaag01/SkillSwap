from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class Institution(BaseModel):
    name = models.CharField(max_length=200, unique=True)
    short_name = models.CharField(max_length=40, blank=True)
    city = models.CharField(max_length=80)
    state = models.CharField(max_length=80)
    website = models.URLField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class InstitutionDomain(BaseModel):
    """An email domain that proves enrolment, for example iitb.ac.in."""

    institution = models.ForeignKey(Institution, on_delete=models.CASCADE, related_name="domains")
    domain = models.CharField(max_length=120, unique=True)

    def __str__(self):
        return self.domain


class InstitutionAdmin(BaseModel):
    institution = models.ForeignKey(Institution, on_delete=models.CASCADE, related_name="admins")
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="institution_admin"
    )

    def __str__(self):
        return f"{self.user_id} at {self.institution_id}"


class Department(BaseModel):
    name = models.CharField(max_length=120, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name
