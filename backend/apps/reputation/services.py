"""Reputation: five visible components, 100 points. See docs/11-reputation.md."""

from collections import defaultdict

from django.db import IntegrityError, transaction
from django.db.models import Count

from apps.accounts.models import User
from apps.collaboration.models import LearningSession
from apps.core.exceptions import DomainError, InvalidInput, NotAllowed
from apps.notifications.models import Notification
from apps.notifications.services import notify
from apps.profiles.models import StudentProfile
from apps.projects.models import Contribution, Project
from apps.skills.models import SkillEndorsement, StudentSkill

from .models import Review

# key: (points, amount that earns all of them)
SESSIONS = (30, 10)
PROJECTS = (25, 4)
CONTRIBUTIONS = (15, 12)
FEEDBACK = (20, 5)
VERIFIED = (10, 4)

# Working with one friend again and again stops adding points.
MAX_SESSIONS_PER_PARTNER = 3
MAX_CONTRIBUTIONS_PER_PROJECT = 5


def _points(setting, amount) -> float:
    points, full = setting
    return round(points * min(1.0, amount / full), 1)


def _session_amount(user) -> tuple[int, int]:
    per_partner: dict = defaultdict(int)
    pairs = LearningSession.involving(user).filter(status=LearningSession.Status.COMPLETED)
    for organizer, partner in pairs.values_list("organizer", "partner"):
        per_partner[partner if organizer == user.pk else organizer] += 1
    counted = sum(min(n, MAX_SESSIONS_PER_PARTNER) for n in per_partner.values())
    return sum(per_partner.values()), counted


def _feedback(user) -> tuple[int, float]:
    """Number of different reviewers and their average. Each reviewer counts once."""
    by_reviewer = defaultdict(list)
    for review in Review.objects.filter(reviewee=user, hidden_at__isnull=True):
        by_reviewer[review.reviewer_id].append(review.average)
    if not by_reviewer:
        return 0, 0.0
    averages = [sum(values) / len(values) for values in by_reviewer.values()]
    return len(averages), sum(averages) / len(averages)


def breakdown(user) -> dict:
    """The score and exactly how it was reached."""
    from apps.portfolios.models import Achievement
    from apps.skills.models import AssessmentAttempt

    profile = user.profile
    sessions, counted_sessions = _session_amount(user)
    projects = Project.objects.successful().filter(pk__in=user.project_memberships.values("project")).count()
    per_project = (
        Contribution.objects.filter(author=user, confirmed_at__isnull=False, project__hidden_at__isnull=True)
        .order_by()
        .values("project")
        .annotate(n=Count("pk"))
        .values_list("n", flat=True)
    )
    contributions = sum(min(n, MAX_CONTRIBUTIONS_PER_PROJECT) for n in per_project)
    reviewers, average = _feedback(user)
    verified = (
        AssessmentAttempt.objects.filter(student=profile, passed=True).values("skill").distinct().count()
        + Achievement.objects.filter(student=profile, status=Achievement.Status.VERIFIED).count()
        + bool(profile.college_verified_at)
    )
    feedback_points = round(_points(FEEDBACK, reviewers) * max(0.0, average - 1) / 4, 1)

    components = [
        (
            "sessions",
            "Completed sessions",
            SESSIONS,
            _points(SESSIONS, counted_sessions),
            sessions,
            f"Both people confirmed. Up to {MAX_SESSIONS_PER_PARTNER} sessions count for each partner.",
        ),
        (
            "projects",
            "Completed team projects",
            PROJECTS,
            _points(PROJECTS, projects),
            projects,
            "Projects with at least two members and one finished milestone.",
        ),
        (
            "contributions",
            "Confirmed contributions",
            CONTRIBUTIONS,
            _points(CONTRIBUTIONS, contributions),
            contributions,
            "Work that a teammate confirmed.",
        ),
        (
            "feedback",
            "Peer feedback",
            FEEDBACK,
            feedback_points,
            reviewers,
            f"Average {average:.1f} of 5. Each reviewer counts once."
            if reviewers
            else "Feedback from people you worked with.",
        ),
        (
            "verified",
            "Verified achievements",
            VERIFIED,
            _points(VERIFIED, verified),
            verified,
            "Passed assessments, verified college and verified achievements.",
        ),
    ]
    return {
        "score": round(sum(c[3] for c in components), 1),
        "components": [
            {
                "key": key,
                "label": label,
                "points": points,
                "max_points": setting[0],
                "count": count,
                "explanation": text,
            }
            for key, label, setting, points, count, text in components
        ],
    }


def refresh_score(user):
    """The only place that writes the cached score."""
    if StudentProfile.objects.filter(user=user).exists():
        user = User.objects.select_related("profile").get(pk=user.pk)
        StudentProfile.objects.filter(user=user).update(reputation_score=breakdown(user)["score"])


# --- Reviews ---------------------------------------------------------------
def _reviewable_skills(reviewee, session, project):
    """Skills of the reviewee that this work could have shown."""
    if session:
        taught = session.teacher_id in (None, reviewee.pk)
        shown = [session.skill_id] if taught else []
    else:
        shown = set(project.required_skills.values_list("skill", flat=True)) | set(
            Contribution.objects.filter(project=project, author=reviewee).values_list("skills", flat=True)
        )
    return StudentSkill.objects.filter(
        student__user=reviewee, kind=StudentSkill.Kind.OFFERED, skill__in=shown
    ).select_related("skill")


def pending_reviews(user) -> list[dict]:
    """People the user worked with and has not reviewed yet."""
    given = Review.objects.filter(reviewer=user)
    done = set(given.values_list("reviewee", "session", "project"))
    items = []
    sessions = (
        LearningSession.involving(user)
        .filter(status=LearningSession.Status.COMPLETED)
        .select_related("skill", "organizer__profile", "partner__profile")
        .order_by("-completed_at")[:50]
    )
    for session in sessions:
        other = session.other(user)
        if other.is_active and (other.pk, session.pk, None) not in done:
            items.append(
                {
                    "person": other,
                    "session_id": session.pk,
                    "project_id": None,
                    "title": session.topic,
                    "completed_at": session.completed_at,
                    "skills": _reviewable_skills(other, session, None),
                }
            )
    projects = (
        Project.objects.filter(members__user=user, status=Project.Status.COMPLETED)
        .prefetch_related("members__user__profile")
        .order_by("-completed_at")[:20]
    )
    for project in projects:
        for member in project.members.all():
            if (
                member.user_id != user.pk
                and member.user.is_active
                and (member.user_id, None, project.pk) not in done
            ):
                items.append(
                    {
                        "person": member.user,
                        "session_id": None,
                        "project_id": project.pk,
                        "title": project.title,
                        "completed_at": project.completed_at,
                        "skills": _reviewable_skills(member.user, None, project),
                    }
                )
    return items


@transaction.atomic
def create_review(reviewer, *, reviewee, session=None, project=None, endorsed_skills=(), **ratings) -> Review:
    if bool(session) == bool(project):
        raise InvalidInput("session_id", "Choose one session or one project.")
    if reviewer.pk == reviewee.pk:
        raise NotAllowed("You cannot review yourself.")
    if session:
        people, completed = {session.organizer_id, session.partner_id}, session.status == "COMPLETED"
    else:
        people = set(project.members.values_list("user", flat=True))
        completed = project.status == Project.Status.COMPLETED
    if reviewer.pk not in people or reviewee.pk not in people:
        raise NotAllowed("You can review only people you worked with.", "not_a_collaborator")
    if not completed:
        raise DomainError("not_completed", "Feedback opens when the work is completed.")
    try:
        with transaction.atomic():
            review = Review.objects.create(
                reviewer=reviewer, reviewee=reviewee, session=session, project=project, **ratings
            )
    except IntegrityError as exc:
        raise DomainError("already_reviewed", "You already gave feedback for this.") from exc

    allowed = {s.skill_id: s for s in _reviewable_skills(reviewee, session, project)}
    for skill in endorsed_skills:
        if skill.pk not in allowed:
            raise InvalidInput("endorsed_skill_ids", f"{skill.name} was not part of this work.")
        SkillEndorsement.objects.get_or_create(student_skill=allowed[skill.pk], endorser=reviewer)
    refresh_score(reviewee)
    notify(
        reviewee,
        Notification.Kind.REVIEW_RECEIVED,
        f"{reviewer.full_name} gave you feedback",
        body=review.comment,
        link="/portfolio",
    )
    return review
