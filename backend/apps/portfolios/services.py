from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.accounts.models import Block, User
from apps.accounts.serializers import PERSON_RELATED, person_related
from apps.collaboration.models import LearningSession
from apps.core.exceptions import DomainError, InvalidInput
from apps.notifications.models import Notification
from apps.notifications.services import notify
from apps.projects.models import Contribution, Project, ProjectMember
from apps.reputation.services import breakdown, refresh_score
from apps.skills.models import StudentSkill

from .models import Achievement, Portfolio

MAX_ITEMS = 30
Visibility = Portfolio.Visibility


def find_for_viewer(viewer, handle) -> Portfolio:
    """Raises DoesNotExist when this viewer may not see it, so a private one looks missing."""
    portfolio = Portfolio.objects.select_related(
        "student__user", *[f"student__{path.removeprefix('profile__')}" for path in PERSON_RELATED]
    ).get(student__handle=handle)
    owner = portfolio.student.user
    is_member = viewer.is_authenticated
    if is_member and (viewer.pk == owner.pk or viewer.role == User.Role.PLATFORM_ADMIN):
        return portfolio
    if (
        not owner.is_active
        or not owner.email_verified_at
        or portfolio.visibility == Visibility.PRIVATE
        or (portfolio.visibility == Visibility.STUDENTS and not is_member)
        or (is_member and Block.between(viewer, owner))
    ):
        raise Portfolio.DoesNotExist
    return portfolio


def contents(portfolio) -> dict:
    """Everything on the page. Projects, work and sessions come from platform records."""
    student, user = portfolio.student, portfolio.student.user
    memberships = (
        ProjectMember.objects.filter(
            user=user, project__status=Project.Status.COMPLETED, project__hidden_at__isnull=True
        )
        .select_related("project")
        .prefetch_related("project__required_skills__skill", "project__members")
        .order_by("-project__completed_at")
    )
    contributions = (
        Contribution.objects.filter(author=user, confirmed_at__isnull=False, project__hidden_at__isnull=True)
        .filter(~Q(project__status=Project.Status.ARCHIVED))
        .select_related("project", *person_related("confirmed_by"))
        .prefetch_related("skills")
    )
    sessions = (
        LearningSession.involving(user)
        .filter(status=LearningSession.Status.COMPLETED)
        .select_related("skill")
        .order_by("-completed_at")
    )
    from apps.reputation.api import visible_reviews

    return {
        "portfolio": portfolio,
        "student": student,
        "skills": StudentSkill.objects.with_trust()
        .filter(student=student, kind="OFFERED")
        .select_related("skill__category"),
        "projects": memberships,
        "contributions": contributions[:50],
        "repositories": portfolio.repositories.all(),
        "achievements": student.achievements.exclude(status=Achievement.Status.REJECTED),
        "sessions": sessions[:20] if portfolio.show_sessions else [],
        "session_count": sessions.count() if portfolio.show_sessions else None,
        "reviews": visible_reviews(user)[:20] if portfolio.show_feedback else [],
        "reputation": breakdown(user) if portfolio.show_reputation else None,
    }


def check_room(queryset):
    if queryset.count() >= MAX_ITEMS:
        raise DomainError("too_many", f"You can add up to {MAX_ITEMS} items here.")


@transaction.atomic
def save_achievement(student, achievement=None, **fields) -> Achievement:
    """A changed achievement loses its verified status, because the proof was for the old text."""
    if fields.get("achieved_on") and fields["achieved_on"] > timezone.now().date():
        raise InvalidInput("achieved_on", "Choose a date in the past.")
    if achievement is None:
        check_room(student.achievements)
        return Achievement.objects.create(student=student, **fields)
    was_verified = achievement.status == Achievement.Status.VERIFIED
    for name, value in fields.items():
        setattr(achievement, name, value)
    achievement.status, achievement.decision_note = Achievement.Status.SELF_REPORTED, ""
    achievement.save()
    if was_verified:
        refresh_score(student.user)
    return achievement


def request_achievement_review(achievement) -> Achievement:
    if achievement.status not in (Achievement.Status.SELF_REPORTED, Achievement.Status.REJECTED):
        raise DomainError("wrong_state", f"This is {achievement.get_status_display().lower()}.")
    if not achievement.proof_url:
        raise InvalidInput("proof_url", "Add a link that proves this achievement.")
    achievement.status = Achievement.Status.PENDING
    achievement.save(update_fields=["status", "updated_at"])
    return achievement


@transaction.atomic
def decide_achievement(admin, achievement_id, *, approve, note="") -> Achievement:
    from apps.moderation.services import audit

    item = (
        Achievement.objects.select_for_update(of=("self",))
        .select_related("student__user")
        .get(pk=achievement_id)
    )
    if item.status != Achievement.Status.PENDING:
        raise DomainError("already_decided", "This achievement is not waiting for review.")
    if not approve and not note:
        raise InvalidInput("note", "Tell the student what is missing.")
    item.status = Achievement.Status.VERIFIED if approve else Achievement.Status.REJECTED
    item.decision_note, item.reviewed_by, item.reviewed_at = note, admin, timezone.now()
    item.save()
    refresh_score(item.student.user)
    notify(
        item.student.user,
        Notification.Kind.VERIFICATION,
        f"{item.title} is verified" if approve else f"We could not verify {item.title}",
        body=note,
        link="/portfolio",
        email=True,
    )
    audit(
        admin,
        "achievement.verified" if approve else "achievement.rejected",
        item.student.user,
        achievement=item.title,
        note=note,
    )
    return item
