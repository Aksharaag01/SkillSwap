"""Matching against the database. Formulas live in scoring.py."""

from collections.abc import Iterable

from django.db import connection, transaction
from django.db.models import Prefetch, Q
from django.utils import timezone

from apps.accounts.models import Block, User
from apps.opportunities.models import Opportunity
from apps.profiles.models import StudentProfile
from apps.projects.models import Project
from apps.skills.models import Proficiency, Skill, StudentSkill

from . import scoring
from .models import Match

MATCH_LOCK = 7401  # PostgreSQL advisory lock: one refresh writes the table at a time.
MAX_PROJECTS_SCORED = 300
MAX_CANDIDATES_SCORED = 500
SCORE_FIELDS = [
    "score",
    "skill_score",
    "goal_score",
    "availability_score",
    "preference_score",
    "is_reciprocal",
    "reasons",
]


def eligible_students():
    """Profiles that other students may be shown."""
    return StudentProfile.objects.filter(
        user__is_active=True,
        user__role=User.Role.STUDENT,
        user__email_verified_at__isnull=False,
        onboarding_completed_at__isnull=False,
        is_discoverable=True,
    )


def visible_to(user):
    """Eligible profiles, without the user and without anyone blocked in either direction."""
    return (
        eligible_students()
        .exclude(user=user)
        .exclude(user__in=Block.objects.filter(blocker=user).values("blocked"))
        .exclude(user__in=Block.objects.filter(blocked=user).values("blocker"))
    )


# --- Loading facts ---------------------------------------------------------
def with_facts(profiles):
    return profiles.prefetch_related(
        Prefetch("skills", queryset=StudentSkill.objects.only("student", "skill", "kind", "proficiency")),
        "interests",
        "availability",
    )


def _minutes(value) -> int:
    return value.hour * 60 + value.minute


def facts(profile) -> scoring.Facts:
    skills = list(profile.skills.all())
    return scoring.Facts(
        id=profile.pk,
        offered={s.skill_id: s.proficiency for s in skills if s.kind == StudentSkill.Kind.OFFERED},
        wanted={s.skill_id: s.proficiency for s in skills if s.kind == StudentSkill.Kind.WANTED},
        goals=frozenset(profile.goals),
        interests=frozenset(i.pk for i in profile.interests.all()),
        slots=tuple(
            (a.weekday, _minutes(a.start_time), _minutes(a.end_time)) for a in profile.availability.all()
        ),
        mode=profile.collaboration_mode,
        commitment=profile.commitment,
        institution=profile.institution_id,
    )


def skill_names(ids: Iterable) -> dict:
    return dict(Skill.objects.filter(pk__in=set(ids)).values_list("pk", "name"))


# --- A. Learning matches ---------------------------------------------------
def _row(student, candidate, result) -> Match:
    return Match(
        student_id=student.id,
        candidate_id=candidate.id,
        score=result.score,
        skill_score=round(result.skill.score, 1),
        goal_score=round(result.goal.score, 1),
        availability_score=round(result.availability.score, 1),
        preference_score=round(result.preference.score, 1),
        is_reciprocal=result.reciprocal,
        reasons=result.reasons,
        updated_at=timezone.now(),
    )


@transaction.atomic
def refresh(profile_id) -> int:
    """Recompute every match to and from one student. Returns how many matches they have."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(%s)", [MATCH_LOCK])
    # Clear the flag before reading. A change made meanwhile sets it again.
    if not StudentProfile.objects.filter(pk=profile_id).update(matches_stale=False):
        return 0
    profile = with_facts(StudentProfile.objects.select_related("user")).get(pk=profile_id)
    me = facts(profile)
    others = [
        facts(p)
        for p in with_facts(
            visible_to(profile.user)
            .filter(
                Q(skills__kind="OFFERED", skills__skill__in=me.wanted)
                | Q(skills__kind="WANTED", skills__skill__in=me.offered)
            )
            .distinct()
        )
    ]
    names = skill_names([*me.offered, *me.wanted])
    shown_to_others = eligible_students().filter(pk=profile_id).exists()

    rows = []
    for other in others:
        if me.wanted.keys() & other.offered.keys():
            rows.append(_row(me, other, scoring.learning_match(me, other, names)))
        if shown_to_others and other.wanted.keys() & me.offered.keys():
            rows.append(_row(other, me, scoring.learning_match(other, me, names)))

    mine = [r.candidate_id for r in rows if r.student_id == me.id]
    theirs = [r.student_id for r in rows if r.candidate_id == me.id]
    Match.objects.filter(student=profile).exclude(candidate__in=mine).delete()
    Match.objects.filter(candidate=profile).exclude(student__in=theirs).delete()
    Match.objects.bulk_create(
        rows,
        update_conflicts=True,
        unique_fields=["student", "candidate"],
        update_fields=[*SCORE_FIELDS, "updated_at"],
        batch_size=500,
    )
    return len(mine)


def learning_matches(user):
    """Ranked matches for a student. Refreshes first if the stored list is out of date."""
    profile = StudentProfile.objects.only("pk", "matches_stale").get(user=user)
    if profile.matches_stale:
        refresh(profile.pk)
    return Match.objects.filter(student=profile, candidate__in=visible_to(user)).order_by(
        "-score", "-candidate__reputation_score", "candidate_id"
    )


def remove_pair(user, other):
    Match.objects.filter(
        Q(student__user=user, candidate__user=other) | Q(student__user=other, candidate__user=user)
    ).delete()


# --- B. Project team matches -----------------------------------------------
def missing_skills_map(projects) -> dict:
    """For each project id, the required skills that no member offers at the preferred level.

    Projects must have `required_skills` prefetched. Uses one query for any number of projects.
    """
    missing = {p.pk: {ps.skill_id: ps.min_proficiency for ps in p.required_skills.all()} for p in projects}
    member_skills = StudentSkill.objects.filter(
        kind=StudentSkill.Kind.OFFERED, student__user__project_memberships__project__in=list(missing)
    ).values_list("student__user__project_memberships__project", "skill", "proficiency")
    for project_id, skill, level in member_skills:
        needed = missing.get(project_id, {})
        if skill in needed and level >= needed[skill]:
            del needed[skill]
    return missing


def missing_skills(project) -> dict:
    return missing_skills_map([project])[project.pk]


def _project_goals(project) -> tuple[dict, str]:
    if project.category == Project.Category.HACKATHON:
        return {"HACKATHON": 1.0, "BUILD": 0.7, "PORTFOLIO": 0.6}, "Hackathons fit the goals"
    return {
        "BUILD": 1.0,
        "PORTFOLIO": 0.8,
        "HACKATHON": 0.7,
        "INTERNSHIP": 0.6,
    }, "Project work fits the goals"


def team_suggestions(project) -> list[tuple[StudentProfile, scoring.Result]]:
    """Students who offer a skill the team is missing, best first."""
    missing = missing_skills(project)
    if not missing:
        return []
    candidates = with_facts(
        visible_to(project.lead)
        .filter(skills__kind="OFFERED", skills__skill__in=missing)
        .exclude(user__project_memberships__project=project)
        .exclude(user__project_invitations__in=project.invitations.filter(status="PENDING"))
        .distinct()
        .order_by("-reputation_score", "pk")
    )[:MAX_CANDIDATES_SCORED]
    lead = facts(with_facts(StudentProfile.objects.all()).get(user=project.lead))
    names = skill_names(missing)
    accepted, phrase = _project_goals(project)
    scored = []
    for profile in candidates:
        person = facts(profile)
        scored.append(
            (
                profile,
                scoring.Result(
                    scoring.needed_skills(missing, person.offered, names, "Brings"),
                    scoring.wanted_goal(person, accepted, phrase),
                    scoring.availability(lead, person),
                    scoring.preferences(lead, person),
                ),
            )
        )
    return sorted(scored, key=lambda item: (-item[1].score, -item[0].reputation_score, str(item[0].pk)))


# --- C. Opportunity matches ------------------------------------------------
OPPORTUNITY_GOALS = {
    Opportunity.Kind.INTERNSHIP: ({"INTERNSHIP": 1.0, "PORTFOLIO": 0.6}, "You are looking for internships"),
    Opportunity.Kind.PROJECT: ({"BUILD": 1.0, "INTERNSHIP": 0.8, "PORTFOLIO": 0.8}, "Fits your goals"),
    Opportunity.Kind.CHALLENGE: ({"HACKATHON": 1.0, "BUILD": 0.7, "PORTFOLIO": 0.8}, "Fits your goals"),
}


def opportunity_matches(user) -> list[dict]:
    """Open projects and published opportunities that need a skill the student offers."""
    profile = with_facts(StudentProfile.objects.all()).get(user=user)
    me = facts(profile)
    if not me.offered:
        return []
    names = skill_names(me.offered)
    items = []

    projects = (
        Project.objects.filter(
            status=Project.Status.RECRUITING,
            hidden_at__isnull=True,
            lead__profile__in=StudentProfile.objects.filter(pk__in=visible_to(user).values("pk")),
            required_skills__skill__in=me.offered,
        )
        .exclude(members__user=user)
        .distinct()
        .order_by("-created_at")
        .prefetch_related("required_skills", "members")
    )[:MAX_PROJECTS_SCORED]
    leads = {
        p.user_id: facts(p)
        for p in with_facts(StudentProfile.objects.filter(user__in=[p.lead_id for p in projects]))
    }
    missing_by_project = missing_skills_map(projects)
    for project in projects:
        missing = missing_by_project[project.pk]
        if len(project.members.all()) >= project.team_size or not missing.keys() & me.offered.keys():
            continue
        accepted, phrase = _project_goals(project)
        items.append(
            (
                "project",
                project,
                scoring.Result(
                    scoring.needed_skills(missing, me.offered, names, "The team needs"),
                    scoring.wanted_goal(me, accepted, phrase.replace("the goals", "your goals")),
                    scoring.availability(me, leads[project.lead_id]),
                    scoring.preferences(me, leads[project.lead_id]),
                ),
            )
        )

    opportunities = open_opportunities().filter(skills__in=me.offered).distinct().prefetch_related("skills")
    for opportunity in opportunities:
        accepted, phrase = OPPORTUNITY_GOALS[opportunity.kind]
        needs = {s.pk: Proficiency.INTERMEDIATE for s in opportunity.skills.all()}
        if me.mode:
            fit = scoring.mode_fit(me.mode, opportunity.mode, same_campus=True)
            preference = scoring.Component(100 * fit, ("Matches how you like to work",) if fit == 1 else ())
        else:
            preference = scoring.Component(scoring.NEUTRAL, ("Collaboration preferences are not set yet",))
        items.append(
            (
                "opportunity",
                opportunity,
                scoring.Result(
                    scoring.needed_skills(needs, me.offered, names, "Uses your skill in"),
                    scoring.wanted_goal(me, accepted, phrase),
                    scoring.Component(scoring.NEUTRAL),  # Companies do not publish weekly hours.
                    preference,
                ),
            )
        )
    items.sort(key=lambda item: (-item[2].score, str(item[1].pk)))
    return [{"type": kind, "object": obj, "result": result} for kind, obj, result in items]


def open_opportunities():
    from apps.core.dates import local_today

    return Opportunity.objects.filter(is_published=True, closes_on__gte=local_today()).select_related(
        "company"
    )
