from django.db.models import Exists, OuterRef, Prefetch

from apps.matching.services import learning_matches, visible_to
from apps.skills.models import Proficiency, StudentSkill

from .serializers import score_from_match

SECTION_SIZE = 6


def for_cards(profiles):
    """Load everything StudentCardSerializer needs in a fixed number of queries."""
    # `profile.user.profile` is this same profile, so its college is loaded from here.
    return profiles.select_related("portfolio", "user", "institution", "department").prefetch_related(
        Prefetch("skills", queryset=StudentSkill.objects.with_trust().select_related("skill__category"))
    )


def scores_for(user, profiles) -> dict:
    matches = learning_matches(user).filter(candidate__in=[p.pk for p in profiles])
    return {m.candidate_id: score_from_match(m) for m in matches}


def _from_matches(user, matches):
    ids = list(matches.values_list("candidate", flat=True)[:SECTION_SIZE])
    found = {p.pk: p for p in for_cards(visible_to(user)).filter(pk__in=ids)}
    return [found[pk] for pk in ids if pk in found]


def sections(user) -> dict:
    """The groups on the discovery page. A student can appear in more than one."""
    matches = learning_matches(user)
    people = visible_to(user)
    mine = StudentSkill.objects.filter(student__user=user, kind=StudentSkill.Kind.OFFERED).values("skill")
    offered = StudentSkill.objects.filter(student=OuterRef("pk"), kind=StudentSkill.Kind.OFFERED)
    return {
        "recommended": _from_matches(user, matches),
        "partners": _from_matches(user, matches.filter(is_reciprocal=True)),
        "experts": list(
            for_cards(people.filter(Exists(offered.filter(proficiency__gte=Proficiency.ADVANCED)))).order_by(
                "-reputation_score", "pk"
            )[:SECTION_SIZE]
        ),
        "teammates": list(
            for_cards(
                people.filter(Exists(offered.exclude(skill__in=mine)), goals__overlap=["BUILD", "HACKATHON"])
            ).order_by("-reputation_score", "-user__last_seen_at", "pk")[:SECTION_SIZE]
        ),
        "recently_active": list(
            for_cards(people.filter(user__last_seen_at__isnull=False)).order_by("-user__last_seen_at")[
                :SECTION_SIZE
            ]
        ),
    }
