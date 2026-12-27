"""Product metrics. Definitions are in docs/12-metrics.md."""

from datetime import timedelta

from django.db.models import Count, Q
from django.db.models.functions import Greatest, Least
from django.utils import timezone

from apps.accounts.models import User
from apps.collaboration.models import CollaborationRequest, LearningSession
from apps.core.dates import local_today, month_bounds, recent_months
from apps.institutions.models import Institution
from apps.moderation.models import Report
from apps.portfolios.models import Achievement
from apps.profiles.models import StudentProfile, VerificationRequest
from apps.projects.models import Project, ProjectMilestone
from apps.skills.models import Skill, StudentSkill

from .models import ActivityDay

RequestStatus = CollaborationRequest.Status


def _students():
    return User.objects.filter(role=User.Role.STUDENT, deleted_at__isnull=True)


def _completed_sessions():
    return LearningSession.objects.filter(status=LearningSession.Status.COMPLETED)


def _percent(part, whole):
    return round(100 * part / whole, 1) if whole else None


def month_metrics(year, month) -> dict:
    start, end = month_bounds(year, month)
    during = (start, end)

    def between(field):
        return {f"{field}__gte": during[0], f"{field}__lt": during[1]}

    sessions = _completed_sessions().filter(**between("completed_at")).count()
    projects = Project.objects.successful().filter(**between("completed_at")).count()
    decided = CollaborationRequest.objects.filter(
        status__in=[RequestStatus.ACCEPTED, RequestStatus.REJECTED], **between("responded_at")
    )
    accepted = decided.filter(status=RequestStatus.ACCEPTED).count()
    active = set(
        ActivityDay.objects.filter(date__gte=start.date(), date__lt=end.date(), user__role=User.Role.STUDENT)
        .values_list("user", flat=True)
        .distinct()
    )
    previous = (year, month - 1) if month > 1 else (year - 1, 12)
    before_start, before_end = month_bounds(*previous)
    active_before = set(
        ActivityDay.objects.filter(
            date__gte=before_start.date(), date__lt=before_end.date(), user__role=User.Role.STUDENT
        )
        .values_list("user", flat=True)
        .distinct()
    )
    return {
        "month": f"{year}-{month:02d}",
        "successful_collaborations": sessions + projects,
        "sessions_completed": sessions,
        "projects_completed": projects,
        "registrations": _students().filter(**between("created_at")).count(),
        "active_users": len(active),
        "retention_percent": _percent(len(active & active_before), len(active_before)),
        "matches_accepted": accepted,
        "acceptance_percent": _percent(accepted, decided.count()),
        "milestones_completed": ProjectMilestone.objects.filter(
            status=ProjectMilestone.Status.DONE, **between("completed_at")
        ).count(),
    }


def metrics(months=6) -> dict:
    students = _students().filter(is_active=True)
    total = students.count()
    pairs = (
        _completed_sessions()
        .annotate(low=Least("organizer", "partner"), high=Greatest("organizer", "partner"))
        .order_by()
        .values("low", "high")
        .annotate(n=Count("pk"))
    )
    pair_counts = [row["n"] for row in pairs]
    return {
        "months": [month_metrics(*m) for m in recent_months(months)],
        "profile_completion_percent": _percent(
            students.filter(profile__onboarding_completed_at__isnull=False).count(), total
        ),
        "active_teams": Project.objects.filter(status=Project.Status.IN_PROGRESS, hidden_at__isnull=True)
        .annotate(people=Count("members"))
        .filter(people__gte=2)
        .count(),
        "repeat_collaboration_percent": _percent(sum(n > 1 for n in pair_counts), len(pair_counts)),
    }


def dashboard() -> dict:
    """Aggregated figures only. No list of individual students."""
    today = local_today()
    students = _students()
    active = ActivityDay.objects.filter(
        date__gt=today - timedelta(days=30), user__role=User.Role.STUDENT, user__is_active=True
    )
    open_reports = Report.objects.filter(status=Report.Status.OPEN)
    return {
        "totals": {
            "students": students.count(),
            "active_30_days": active.values("user").distinct().count(),
            "new_7_days": students.filter(created_at__gte=timezone.now() - timedelta(days=7)).count(),
            "completed_collaborations": _completed_sessions().count() + Project.objects.successful().count(),
            "active_projects": Project.objects.filter(
                status__in=[Project.Status.RECRUITING, Project.Status.IN_PROGRESS], hidden_at__isnull=True
            ).count(),
            "open_reports": open_reports.count(),
            "reported_accounts": open_reports.values("reported_user").distinct().count(),
            "pending_verifications": VerificationRequest.objects.filter(status="PENDING").count(),
            "pending_achievements": Achievement.objects.filter(status="PENDING").count(),
        },
        "colleges": [
            {"label": c.short_name or c.name, "value": c.students_count}
            for c in Institution.objects.annotate(
                students_count=Count("students", filter=Q(students__user__is_active=True))
            )
            .filter(students_count__gt=0)
            .order_by("-students_count", "name")[:8]
        ],
        "without_college": StudentProfile.objects.filter(institution__isnull=True).count(),
        "skills": [
            {"label": s.name, "offered": s.offered, "wanted": s.wanted}
            for s in Skill.objects.annotate(
                offered=Count("student_skills", filter=Q(student_skills__kind=StudentSkill.Kind.OFFERED)),
                wanted=Count("student_skills", filter=Q(student_skills__kind=StudentSkill.Kind.WANTED)),
                total=Count("student_skills"),
            )
            .filter(total__gt=0)
            .order_by("-total", "name")[:8]
        ],
        "metrics": metrics(),
    }
