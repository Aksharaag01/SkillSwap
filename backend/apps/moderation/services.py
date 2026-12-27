from datetime import timedelta

from django.db import IntegrityError, transaction
from django.db.models import Count, F, Q
from django.db.models.functions import Greatest, Least, TruncDate
from django.utils import timezone

from apps.accounts.models import User
from apps.collaboration.models import CollaborationRequest, LearningSession
from apps.core import realtime
from apps.core.exceptions import DomainError, InvalidInput, NotAllowed
from apps.messaging.models import Message
from apps.notifications.models import Notification
from apps.notifications.services import notify, queue_email
from apps.projects.models import Project
from apps.reputation.models import Review
from apps.reputation.services import refresh_score

from .models import AuditLog, Report

Target = Report.Target


def audit(actor, action, target, **details) -> AuditLog:
    return AuditLog.objects.create(
        actor=actor,
        action=action,
        target_type=target._meta.model_name,
        target_id=str(target.pk),
        target_label=str(target)[:200],
        details={k: v for k, v in details.items() if v not in ("", None)},
    )


# --- Reports ---------------------------------------------------------------
def _find_target(reporter, target_type, target_id):
    """The reported person and a copy of the content. Only content the reporter can see."""
    from apps.projects.services import visible_projects

    if target_type == Target.USER:
        user = User.objects.exclude(role=User.Role.PLATFORM_ADMIN).get(pk=target_id, deleted_at__isnull=True)
        return user, f"{user.full_name}\n{getattr(getattr(user, 'profile', None), 'bio', '')}".strip()
    if target_type == Target.PROJECT:
        project = visible_projects(reporter).select_related("lead").get(pk=target_id)
        return project.lead, f"{project.title}\n{project.description}"
    if target_type == Target.MESSAGE:
        message = Message.objects.select_related("sender").get(
            pk=target_id, conversation__members__user=reporter
        )
        return message.sender, message.body
    review = Review.objects.select_related("reviewer").get(pk=target_id, reviewee=reporter)
    return review.reviewer, review.comment


def create_report(reporter, *, target_type, target_id, reason, details="") -> Report:
    try:
        reported, snapshot = _find_target(reporter, target_type, target_id)
    except (User.DoesNotExist, Project.DoesNotExist, Message.DoesNotExist, Review.DoesNotExist) as exc:
        raise DomainError("not_found", "We could not find what you are reporting.", 404) from exc
    if reported.pk == reporter.pk:
        raise DomainError("invalid", "You cannot report yourself.", 400)
    try:
        with transaction.atomic():
            return Report.objects.create(
                reporter=reporter,
                reported_user=reported,
                target_type=target_type,
                target_id=target_id,
                snapshot=snapshot,
                reason=reason,
                details=details,
            )
    except IntegrityError as exc:
        raise DomainError("already_reported", "You already reported this. We are looking into it.") from exc


def _hide_content(report):
    now = timezone.now()
    if report.target_type == Target.PROJECT:
        project = Project.objects.filter(pk=report.target_id).first()
        if project:
            project.hidden_at = now
            project.save(update_fields=["hidden_at", "updated_at"])
            for member in project.members.select_related("user"):
                refresh_score(member.user)
    elif report.target_type == Target.MESSAGE:
        Message.objects.filter(pk=report.target_id).update(removed_at=now)
    elif report.target_type == Target.REVIEW:
        review = Review.objects.filter(pk=report.target_id).select_related("reviewee").first()
        if review:
            review.hidden_at = now
            review.save(update_fields=["hidden_at", "updated_at"])
            refresh_score(review.reviewee)
    else:
        raise InvalidInput("action", "A profile cannot be hidden. Warn or suspend the account instead.")


@transaction.atomic
def resolve_report(admin, report_id, *, action, note="") -> Report:
    """action: DISMISS, WARN, HIDE_CONTENT or SUSPEND."""
    report = Report.objects.select_for_update(of=("self",)).select_related("reported_user").get(pk=report_id)
    if report.status != Report.Status.OPEN:
        raise DomainError("already_decided", "This report was already resolved.")
    if action != "DISMISS" and not note:
        raise InvalidInput("note", "Give a reason. The person will see it.")
    if action == "HIDE_CONTENT":
        _hide_content(report)
    if action in ("WARN", "HIDE_CONTENT"):
        title = "Your content was removed" if action == "HIDE_CONTENT" else "A warning about your account"
        notify(report.reported_user, Notification.Kind.SYSTEM, title, body=note, email=True)
    if action == "SUSPEND":
        suspend_user(admin, report.reported_user, reason=note)
    report.status = Report.Status.DISMISSED if action == "DISMISS" else Report.Status.ACTIONED
    report.resolution_note, report.resolved_by, report.resolved_at = note, admin, timezone.now()
    report.save()
    audit(admin, f"report.{action.lower()}", report.reported_user, report=str(report.pk), note=note)
    return report


# --- Accounts --------------------------------------------------------------
@transaction.atomic
def suspend_user(admin, user, *, reason) -> User:
    from apps.matching.models import Match

    if user.pk == admin.pk:
        raise NotAllowed("You cannot suspend your own account.")
    if user.role == User.Role.PLATFORM_ADMIN:
        raise NotAllowed("An administrator cannot be suspended here.")
    if not reason:
        raise InvalidInput("reason", "Give a reason. The person will see it.")
    if not user.is_active:
        raise DomainError("already_suspended", "This account is already suspended.")
    user.is_active, user.suspended_reason = False, reason[:300]
    user.save(update_fields=["is_active", "suspended_reason", "updated_at"])
    Match.objects.filter(Q(student__user=user) | Q(candidate__user=user)).delete()
    realtime.disconnect(user.pk)
    queue_email(user.email, "Your SkillSwap account is suspended", [f"Reason: {reason}"])
    audit(admin, "user.suspended", user, reason=reason)
    return user


@transaction.atomic
def restore_user(admin, user) -> User:
    from apps.profiles.services import mark_stale

    if user.is_active:
        raise DomainError("not_suspended", "This account is active.")
    if user.deleted_at:
        raise DomainError("deleted", "This person deleted their account.")
    user.is_active, user.suspended_reason = True, ""
    user.save(update_fields=["is_active", "suspended_reason", "updated_at"])
    if hasattr(user, "profile"):
        mark_stale(user.profile)
    audit(admin, "user.restored", user)
    return user


# --- Suspicious activity ---------------------------------------------------
REPORTERS, REQUESTS, REFUSED_SHARE, SAME_DAY_SESSIONS, PERFECT_REVIEWS = 2, 15, 0.7, 3, 3


def suspicious_activity() -> list[dict]:
    """Patterns for a person to look at. Nothing is punished automatically."""
    now = timezone.now()
    signals = []

    reported = (
        User.objects.filter(is_active=True)
        .annotate(
            n=Count("reports_received__reporter", filter=Q(reports_received__status="OPEN"), distinct=True)
        )
        .filter(n__gte=REPORTERS)
    )
    signals += [
        {"kind": "MANY_REPORTS", "users": [u], "text": f"Reported by {u.n} different people"}
        for u in reported
    ]

    recent = Q(requests_sent__created_at__gt=now - timedelta(days=7))
    refused = recent & Q(requests_sent__status=CollaborationRequest.Status.REJECTED)
    senders = (
        User.objects.filter(is_active=True)
        .annotate(sent=Count("requests_sent", filter=recent), refused=Count("requests_sent", filter=refused))
        .filter(sent__gte=REQUESTS, refused__gte=F("sent") * REFUSED_SHARE)
    )
    signals += [
        {
            "kind": "UNWANTED_REQUESTS",
            "users": [u],
            "text": f"{u.refused} of {u.sent} requests declined in the last 7 days",
        }
        for u in senders
    ]

    pair = {"low": Least("organizer", "partner"), "high": Greatest("organizer", "partner")}
    bursts = (
        LearningSession.objects.filter(
            status=LearningSession.Status.COMPLETED, completed_at__gt=now - timedelta(days=30)
        )
        .annotate(**pair, day=TruncDate("completed_at"))
        .order_by()
        .values("low", "high", "day")
        .annotate(n=Count("pk"))
        .filter(n__gte=SAME_DAY_SESSIONS)
    )
    signals += [
        {
            "kind": "SESSION_BURST",
            "users": [row["low"], row["high"]],
            "text": f"{row['n']} sessions confirmed together on {row['day']:%d %b}",
        }
        for row in bursts
    ]

    perfect = (
        Review.objects.filter(
            hidden_at__isnull=True,
            reliability=5,
            communication=5,
            skill_quality=5,
            created_at__gt=now - timedelta(days=90),
        )
        .order_by()
        .values("reviewer", "reviewee")
        .annotate(n=Count("pk"))
        .filter(n__gte=PERFECT_REVIEWS)
    )
    given = {(row["reviewer"], row["reviewee"]): row["n"] for row in perfect}
    signals += [
        {
            "kind": "REVIEW_EXCHANGE",
            "users": [a, b],
            "text": f"Gave each other {n + given[(b, a)]} perfect reviews in 90 days",
        }
        for (a, b), n in given.items()
        if (b, a) in given and str(a) < str(b)
    ]

    ids = {u for s in signals for u in s["users"] if not isinstance(u, User)}
    people = User.objects.select_related("profile").in_bulk(ids)
    for signal in signals:
        signal["users"] = [u if isinstance(u, User) else people[u] for u in signal["users"]]
    return signals
