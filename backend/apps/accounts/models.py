from django.contrib.auth.models import AbstractBaseUser, BaseUserManager
from django.db import models
from django.db.models import F, Q

from apps.core.models import BaseModel


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra):
        user = self.model(email=self.normalize_email(email), **extra)
        user.set_password(password)
        user.full_clean(exclude=["password"])
        user.save(using=self._db)
        return user

    @classmethod
    def normalize_email(cls, email):
        return (email or "").strip().lower()

    def get_by_natural_key(self, email):
        return self.get(email=self.normalize_email(email))

    def reachable_for(self, user):
        """Active students that `user` may see: nobody blocked in either direction."""
        return (
            self.filter(is_active=True, role=User.Role.STUDENT)
            .exclude(pk=user.pk)
            .exclude(pk__in=Block.objects.filter(blocker=user).values("blocked"))
            .exclude(pk__in=Block.objects.filter(blocked=user).values("blocker"))
        )


class User(AbstractBaseUser, BaseModel):
    class Role(models.TextChoices):
        STUDENT = "STUDENT", "Student"
        COLLEGE_ADMIN = "COLLEGE_ADMIN", "College administrator"
        COMPANY = "COMPANY", "Company"
        PLATFORM_ADMIN = "PLATFORM_ADMIN", "Platform administrator"

    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=120)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.STUDENT)
    is_active = models.BooleanField(default=True)
    suspended_reason = models.CharField(max_length=300, blank=True)
    email_verified_at = models.DateTimeField(null=True, blank=True)
    last_seen_at = models.DateTimeField(null=True, blank=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    class Meta:
        indexes = [
            models.Index(fields=["role", "is_active"]),
            models.Index(fields=["-last_seen_at"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        return self.full_name

    @property
    def is_platform_admin(self):
        return self.role == self.Role.PLATFORM_ADMIN


class Block(BaseModel):
    blocker = models.ForeignKey(User, on_delete=models.CASCADE, related_name="blocks_made")
    blocked = models.ForeignKey(User, on_delete=models.CASCADE, related_name="blocks_received")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["blocker", "blocked"], name="block_unique"),
            models.CheckConstraint(condition=~Q(blocker=F("blocked")), name="block_not_self"),
        ]

    def __str__(self):
        return f"{self.blocker_id} blocks {self.blocked_id}"

    @classmethod
    def between(cls, a, b) -> bool:
        return cls.objects.filter(Q(blocker=a, blocked=b) | Q(blocker=b, blocked=a)).exists()
