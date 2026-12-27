from django.conf import settings
from django.contrib.postgres.fields import ArrayField
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q

from apps.core.files import PrivateStorage
from apps.core.models import BaseModel
from apps.core.validators import github_url, http_url, linkedin_url


class Interest(BaseModel):
    name = models.CharField(max_length=60, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class StudentProfile(BaseModel):
    class Goal(models.TextChoices):
        LEARN = "LEARN", "Learn new skills"
        TEACH = "TEACH", "Teach others"
        BUILD = "BUILD", "Build projects"
        HACKATHON = "HACKATHON", "Join hackathons"
        PORTFOLIO = "PORTFOLIO", "Grow my portfolio"
        INTERNSHIP = "INTERNSHIP", "Find internships"

    class Mode(models.TextChoices):
        ONLINE = "ONLINE", "Online"
        IN_PERSON = "IN_PERSON", "In person"
        FLEXIBLE = "FLEXIBLE", "Either"

    class Commitment(models.TextChoices):
        LIGHT = "LIGHT", "1 to 3 hours a week"
        REGULAR = "REGULAR", "4 to 7 hours a week"
        INTENSIVE = "INTENSIVE", "8 or more hours a week"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    handle = models.SlugField(max_length=60, unique=True)
    institution = models.ForeignKey(
        "institutions.Institution", null=True, blank=True, on_delete=models.PROTECT, related_name="students"
    )
    department = models.ForeignKey(
        "institutions.Department", null=True, blank=True, on_delete=models.PROTECT, related_name="students"
    )
    academic_year = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(6)],
        help_text="1 to 5 for undergraduate years, 6 for postgraduate.",
    )
    college_email = models.EmailField(blank=True)
    college_verified_at = models.DateTimeField(null=True, blank=True)

    avatar = models.ImageField(upload_to="avatars/", blank=True)
    bio = models.CharField(max_length=600, blank=True)
    interests = models.ManyToManyField(Interest, blank=True, related_name="students")
    github_url = models.URLField(blank=True, validators=[github_url])
    linkedin_url = models.URLField(blank=True, validators=[linkedin_url])
    website_url = models.URLField(blank=True, validators=[http_url])

    goals = ArrayField(models.CharField(max_length=20, choices=Goal.choices), default=list, blank=True)
    collaboration_mode = models.CharField(max_length=12, choices=Mode.choices, blank=True)
    commitment = models.CharField(max_length=12, choices=Commitment.choices, blank=True)

    is_discoverable = models.BooleanField(default=True)
    email_notifications = models.BooleanField(default=True)
    onboarding_completed_at = models.DateTimeField(null=True, blank=True)

    # Caches. Written only by reputation.services and matching.services.
    reputation_score = models.DecimalField(max_digits=5, decimal_places=1, default=0)
    matches_stale = models.BooleanField(default=True)

    class Meta:
        indexes = [
            models.Index(fields=["institution", "department"]),
            models.Index(fields=["-reputation_score"]),
            models.Index(fields=["matches_stale"], condition=Q(matches_stale=True), name="profile_stale_idx"),
        ]

    def __str__(self):
        return self.handle


class Availability(BaseModel):
    """A weekly free slot in the platform time zone."""

    class Weekday(models.IntegerChoices):
        MONDAY = 0, "Monday"
        TUESDAY = 1, "Tuesday"
        WEDNESDAY = 2, "Wednesday"
        THURSDAY = 3, "Thursday"
        FRIDAY = 4, "Friday"
        SATURDAY = 5, "Saturday"
        SUNDAY = 6, "Sunday"

    profile = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="availability")
    weekday = models.PositiveSmallIntegerField(choices=Weekday.choices)
    start_time = models.TimeField()
    end_time = models.TimeField()

    class Meta:
        ordering = ["weekday", "start_time"]
        constraints = [
            models.UniqueConstraint(fields=["profile", "weekday", "start_time"], name="availability_unique"),
            models.CheckConstraint(
                condition=Q(end_time__gt=F("start_time")), name="availability_valid_range"
            ),
        ]

    def __str__(self):
        return f"{self.get_weekday_display()} {self.start_time}-{self.end_time}"


class VerificationRequest(BaseModel):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    profile = models.ForeignKey(
        StudentProfile, on_delete=models.CASCADE, related_name="verification_requests"
    )
    institution = models.ForeignKey("institutions.Institution", on_delete=models.PROTECT, related_name="+")
    document = models.FileField(upload_to="verification/", storage=PrivateStorage())
    note = models.CharField(max_length=300, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    decision_note = models.CharField(max_length=300, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [models.Index(fields=["status", "created_at"])]
        constraints = [
            models.UniqueConstraint(
                fields=["profile"], condition=Q(status="PENDING"), name="verification_one_pending"
            )
        ]

    def __str__(self):
        return f"{self.profile_id} {self.status}"
