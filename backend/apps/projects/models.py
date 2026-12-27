from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Count, Q

from apps.core.models import BaseModel
from apps.core.validators import github_url, http_url
from apps.skills.models import Proficiency


class ProjectQuerySet(models.QuerySet):
    def successful(self):
        """Completed projects that count as a real collaboration: two or more members and at
        least one finished milestone. Used by reputation and by the North Star metric."""
        return (
            self.filter(status=Project.Status.COMPLETED, hidden_at__isnull=True)
            .annotate(
                people=Count("members", distinct=True),
                done=Count(
                    "milestones", filter=Q(milestones__status=ProjectMilestone.Status.DONE), distinct=True
                ),
            )
            .filter(people__gte=2, done__gte=1)
        )


class Project(BaseModel):
    class Category(models.TextChoices):
        WEB = "WEB", "Web app"
        MOBILE = "MOBILE", "Mobile app"
        AI_ML = "AI_ML", "AI and machine learning"
        DATA = "DATA", "Data and analytics"
        HARDWARE = "HARDWARE", "Hardware and IoT"
        DESIGN = "DESIGN", "Design"
        RESEARCH = "RESEARCH", "Research"
        HACKATHON = "HACKATHON", "Hackathon"
        SOCIAL = "SOCIAL", "Social impact"
        OTHER = "OTHER", "Other"

    class Status(models.TextChoices):
        RECRUITING = "RECRUITING", "Looking for teammates"
        IN_PROGRESS = "IN_PROGRESS", "In progress"
        COMPLETED = "COMPLETED", "Completed"
        ARCHIVED = "ARCHIVED", "Archived"

    lead = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="projects_led")
    title = models.CharField(max_length=140)
    description = models.TextField(max_length=5000)
    category = models.CharField(max_length=12, choices=Category.choices)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.RECRUITING)
    team_size = models.PositiveSmallIntegerField(validators=[MinValueValidator(2), MaxValueValidator(20)])
    deadline = models.DateField(null=True, blank=True)
    repository_url = models.URLField(blank=True, validators=[github_url])
    demo_url = models.URLField(blank=True, validators=[http_url])
    completed_at = models.DateTimeField(null=True, blank=True)
    hidden_at = models.DateTimeField(null=True, blank=True, help_text="Set by a moderator.")

    objects = ProjectQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "-created_at"]),
            models.Index(fields=["category", "status"]),
        ]

    def __str__(self):
        return self.title


class ProjectSkill(BaseModel):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="required_skills")
    skill = models.ForeignKey("skills.Skill", on_delete=models.PROTECT, related_name="project_skills")
    min_proficiency = models.PositiveSmallIntegerField(
        choices=Proficiency.choices, default=Proficiency.INTERMEDIATE
    )

    class Meta:
        ordering = ["skill__name"]
        constraints = [models.UniqueConstraint(fields=["project", "skill"], name="project_skill_unique")]

    def __str__(self):
        return f"{self.project_id} needs {self.skill_id}"


class ProjectMember(BaseModel):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="members")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="project_memberships"
    )
    role = models.CharField(max_length=80, default="Member")

    class Meta:
        ordering = ["created_at"]
        constraints = [models.UniqueConstraint(fields=["project", "user"], name="project_member_unique")]

    def __str__(self):
        return f"{self.user_id} in {self.project_id}"


class ProjectInvitation(BaseModel):
    class Kind(models.TextChoices):
        INVITE = "INVITE", "Invitation"
        JOIN_REQUEST = "JOIN_REQUEST", "Request to join"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        ACCEPTED = "ACCEPTED", "Accepted"
        REJECTED = "REJECTED", "Rejected"
        CANCELLED = "CANCELLED", "Cancelled"

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="invitations")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="project_invitations",
        help_text="The person who would join.",
    )
    kind = models.CharField(max_length=12, choices=Kind.choices)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    role = models.CharField(max_length=80, blank=True)
    message = models.CharField(max_length=500, blank=True)
    responded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "status"])]
        constraints = [
            models.UniqueConstraint(
                fields=["project", "user"], condition=Q(status="PENDING"), name="invitation_one_pending"
            )
        ]

    def __str__(self):
        return f"{self.kind} {self.user_id} {self.status}"


class ProjectMilestone(BaseModel):
    class Status(models.TextChoices):
        TODO = "TODO", "To do"
        IN_PROGRESS = "IN_PROGRESS", "In progress"
        DONE = "DONE", "Done"

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="milestones")
    title = models.CharField(max_length=160)
    description = models.CharField(max_length=1000, blank=True)
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    due_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.TODO)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["due_date", "created_at"]
        indexes = [models.Index(fields=["status", "completed_at"])]

    def __str__(self):
        return self.title


class Contribution(BaseModel):
    """Work a member did. It counts as proof only after a teammate confirms it."""

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="contributions")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="contributions"
    )
    title = models.CharField(max_length=160)
    description = models.CharField(max_length=1000, blank=True)
    url = models.URLField(blank=True, validators=[http_url])
    skills = models.ManyToManyField("skills.Skill", blank=True, related_name="contributions")
    confirmed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    confirmed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title
