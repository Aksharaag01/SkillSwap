from datetime import timedelta
from itertools import count

import pytest
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.collaboration.models import CollaborationRequest, LearningSession
from apps.institutions.models import Department, Institution, InstitutionDomain
from apps.profiles.models import Availability
from apps.profiles.services import create_profile
from apps.projects import services as projects
from apps.skills.models import Skill, SkillCategory, StudentSkill

PASSWORD = "correct-horse-battery"
API = "/api/v1"
numbers = count(1)


@pytest.fixture(autouse=True)
def clean_cache():
    cache.clear()


@pytest.fixture
def college(db):
    institution = Institution.objects.create(name="Test College", short_name="TC", city="Pune", state="MH")
    InstitutionDomain.objects.create(institution=institution, domain="test.ac.in")
    return institution


@pytest.fixture
def department(db):
    return Department.objects.create(name="Computer Science")


@pytest.fixture
def skill(db):
    """skill("Python") returns the same row each time."""
    category = SkillCategory.objects.create(name="General")
    return lambda name: Skill.objects.get_or_create(name=name, defaults={"category": category})[0]


@pytest.fixture
def student(college, department, skill):
    """Create a ready-to-use student: student("Asha", offers={"Python": 3}, wants={"React": 2})."""

    def make(name="Student", *, offers=None, wants=None, slots=(), verified=True, onboarded=True, **fields):
        user = User.objects.create_user(
            email=f"{name.lower().replace(' ', '.')}{next(numbers)}@example.com",
            password=PASSWORD,
            full_name=name,
            email_verified_at=timezone.now() if verified else None,
        )
        profile = create_profile(user)
        values = {"institution": college, "department": department, "academic_year": 2, **fields}
        for key, value in values.items():
            setattr(profile, key, value)
        profile.onboarding_completed_at = timezone.now() if onboarded else None
        profile.save()
        for kind, skills in (("OFFERED", offers or {}), ("WANTED", wants or {})):
            for skill_name, level in skills.items():
                StudentSkill.objects.create(
                    student=profile, skill=skill(skill_name), kind=kind, proficiency=level
                )
        for weekday, start, end in slots:
            Availability.objects.create(profile=profile, weekday=weekday, start_time=start, end_time=end)
        return user

    return make


@pytest.fixture
def admin(db):
    return User.objects.create_user(
        email="admin@example.com",
        password=PASSWORD,
        full_name="Admin",
        role=User.Role.PLATFORM_ADMIN,
        email_verified_at=timezone.now(),
    )


class Client(APIClient):
    """Paths are relative to /api/v1 and bodies are JSON."""

    def generic(self, method, path, *args, **kwargs):
        return super().generic(method, path if path.startswith("/api") else API + path, *args, **kwargs)


@pytest.fixture
def client_for():
    def make(user=None):
        client = Client()
        client.default_format = "json"
        if user:
            client.force_login(user)
        return client

    return make


@pytest.fixture
def connect(db):
    """Make two people connected, as if one accepted the other's request."""

    def make(a, b):
        return CollaborationRequest.objects.create(
            sender=a, recipient=b, kind="TEAM_UP", status="ACCEPTED", responded_at=timezone.now()
        )

    return make


@pytest.fixture
def past_session(skill):
    """A scheduled session that has just ended. status="COMPLETED" gives a finished one."""

    def make(organizer, partner, skill_name="Python", status="ACCEPTED", teacher="partner", **fields):
        end = fields.pop("ends_at", timezone.now() - timedelta(minutes=5))
        done = status == "COMPLETED"
        return LearningSession.objects.create(
            organizer=organizer,
            partner=partner,
            skill=skill(skill_name),
            topic="Basics",
            teacher={"partner": partner, "organizer": organizer, None: None}[teacher],
            starts_at=end - timedelta(hours=1),
            ends_at=end,
            status=status,
            completed_at=end if done else None,
            **fields,
        )

    return make


@pytest.fixture
def project(skill):
    def make(lead, *, members=(), needs=None, **fields):
        item = projects.create_project(
            lead,
            skills=[
                {"skill": skill(name), "min_proficiency": level}
                for name, level in (needs or {"Python": 2}).items()
            ],
            **{
                "title": "Test project",
                "description": "Something useful",
                "category": "WEB",
                "team_size": 4,
                **fields,
            },
        )
        for member in members:
            item.members.create(user=member, role="Member")
        return item

    return make


@pytest.fixture
def commit(django_capture_on_commit_callbacks):
    """Run work that waits for the transaction to commit, such as emails."""
    return lambda: django_capture_on_commit_callbacks(execute=True)
