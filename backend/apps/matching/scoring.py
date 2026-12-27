"""Explainable match scoring. Pure functions with no database access.

MATCH SCORE = 40% skills + 25% goals + 20% availability + 15% collaboration preferences

Every component is 0 to 100. A component with missing data scores NEUTRAL, so an incomplete
profile is neither rewarded nor excluded, and the explanation says what is missing.
"""

from dataclasses import dataclass, field

WEIGHTS = {"skill": 0.40, "goal": 0.25, "availability": 0.20, "preference": 0.15}
NEUTRAL = 50.0

# In a learning match, what you can learn matters more than what you can give back.
FORWARD_WEIGHT, REVERSE_WEIGHT = 0.65, 0.35
# One strong skill fit is worth more than several weak ones.
BEST_WEIGHT, COVERAGE_WEIGHT = 0.70, 0.30
# How well an offered level serves a needed level, by how many levels it falls short.
LEVEL_FIT = {0: 1.0, 1: 0.6, 2: 0.3, 3: 0.1}
# Three shared hours a week is enough for a full availability score.
FULL_OVERLAP_MINUTES = 180

LEVEL_NAMES = {1: "beginner", 2: "intermediate", 3: "advanced", 4: "expert"}
DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
GOAL_PHRASES = {
    "LEARN": "learn new skills",
    "TEACH": "teach others",
    "BUILD": "build projects",
    "HACKATHON": "join hackathons",
    "PORTFOLIO": "grow a portfolio",
    "INTERNSHIP": "find internships",
}
COMMITMENT_ORDER = ["LIGHT", "REGULAR", "INTENSIVE"]


@dataclass(frozen=True)
class Facts:
    """Everything the scoring needs to know about one student."""

    id: object
    offered: dict = field(default_factory=dict)  # skill id -> level 1..4
    wanted: dict = field(default_factory=dict)  # skill id -> target level 1..4
    goals: frozenset = frozenset()
    interests: frozenset = frozenset()
    slots: tuple = ()  # (weekday, start minute, end minute)
    mode: str = ""
    commitment: str = ""
    institution: object = None


@dataclass(frozen=True)
class Component:
    score: float
    reasons: tuple = ()


@dataclass(frozen=True)
class Result:
    skill: Component
    goal: Component
    availability: Component
    preference: Component
    reciprocal: bool = False

    @property
    def score(self) -> float:
        total = sum(getattr(self, name).score * weight for name, weight in WEIGHTS.items())
        return round(min(100.0, max(0.0, total)), 1)

    @property
    def reasons(self) -> list[dict]:
        return [{"component": name, "text": text} for name in WEIGHTS for text in getattr(self, name).reasons]


# --- Skills ----------------------------------------------------------------
def level_fit(offered: int, needed: int) -> float:
    return LEVEL_FIT[max(0, needed - offered)]


def coverage(needs: dict, offers: dict) -> tuple[float, list]:
    """How well `offers` serves `needs`, 0 to 1, and the matched skill ids, best first."""
    fits = {skill: level_fit(offers[skill], level) for skill, level in needs.items() if skill in offers}
    if not fits:
        return 0.0, []
    ranked = sorted(fits, key=lambda skill: (-fits[skill], -offers[skill], str(skill)))
    best = fits[ranked[0]]
    return BEST_WEIGHT * best + COVERAGE_WEIGHT * sum(fits.values()) / len(needs), ranked


def _list(names, limit=3) -> str:
    names = list(names)
    if len(names) > limit:
        names = [*names[:limit], f"{len(names) - limit} more"]
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def learning_skills(me: Facts, other: Facts, names: dict) -> tuple[Component, bool]:
    forward, teaches = coverage(me.wanted, other.offered)
    reverse, learns = coverage(other.wanted, me.offered)
    reasons = []
    if teaches:
        described = [f"{names.get(s, 'a skill')} ({LEVEL_NAMES[other.offered[s]]})" for s in teaches]
        reasons.append(f"Can teach you {_list(described)}")
    if learns:
        reasons.append(f"Wants to learn {_list(names.get(s, 'a skill') for s in learns)} from you")
    score = 100 * (FORWARD_WEIGHT * forward + REVERSE_WEIGHT * reverse)
    return Component(score, tuple(reasons)), bool(teaches and learns)


def needed_skills(needs: dict, offers: dict, names: dict, prefix: str) -> Component:
    covered, skills = coverage(needs, offers)
    reasons = (f"{prefix} {_list(names.get(s, 'a skill') for s in skills)}",) if skills else ()
    return Component(100 * covered, reasons)


# --- Goals -----------------------------------------------------------------
def shared_goals(me: Facts, other: Facts) -> Component:
    """60% goals, 40% interests. Learning and teaching count as goals that fit together."""
    parts, reasons = [], []
    if me.goals and other.goals:
        fitting = me.goals & other.goals
        pairs = {
            mine
            for mine, theirs in (("LEARN", "TEACH"), ("TEACH", "LEARN"))
            if mine in me.goals and theirs in other.goals
        }
        parts.append((0.6, len(fitting | pairs) / min(len(me.goals), len(other.goals))))
        if fitting:
            reasons.append(f"You both want to {_list(GOAL_PHRASES[g] for g in sorted(fitting))}")
    if me.interests and other.interests:
        common = len(me.interests & other.interests)
        parts.append((0.4, min(1.0, common / min(3, len(me.interests), len(other.interests)))))
        if common:
            reasons.append(f"{common} shared interest{'s' if common > 1 else ''}")
    if not parts:
        return Component(NEUTRAL, ("Goals and interests are not set yet",))
    weight = sum(w for w, _ in parts)
    return Component(100 * min(1.0, sum(w * min(1.0, v) for w, v in parts) / weight), tuple(reasons))


def wanted_goal(me: Facts, accepted: dict, phrase: str) -> Component:
    """Compare one student's goals with what a project or opportunity offers.

    `accepted` maps a goal to how well it fits, 0 to 1.
    """
    if not me.goals:
        return Component(NEUTRAL, ("Goals are not set yet",))
    best = max((accepted.get(goal, 0.0) for goal in me.goals), default=0.0)
    return Component(100 * best, (phrase,) if best >= 0.6 else ())


# --- Availability ----------------------------------------------------------
def overlap_minutes(a: tuple, b: tuple) -> dict:
    """Shared minutes for each weekday."""
    days: dict[int, int] = {}
    for day, start, end in a:
        for other_day, other_start, other_end in b:
            if day == other_day and (shared := min(end, other_end) - max(start, other_start)) > 0:
                days[day] = days.get(day, 0) + shared
    return days


def availability(me: Facts, other: Facts) -> Component:
    if not me.slots or not other.slots:
        return Component(NEUTRAL, ("Weekly availability is not set yet",))
    days = overlap_minutes(me.slots, other.slots)
    total = sum(days.values())
    if not total:
        return Component(0.0, ("No shared free time yet",))
    hours = total / 60
    amount = f"{hours:g}" if hours == round(hours, 1) else f"{hours:.1f}"
    unit = "hour" if amount == "1" else "hours"
    names = _list(DAY_NAMES[d] for d in sorted(days))
    return Component(
        100 * min(1.0, total / FULL_OVERLAP_MINUTES), (f"{amount} shared {unit} a week on {names}",)
    )


# --- Preferences -----------------------------------------------------------
def mode_fit(me: str, other: str, same_campus: bool) -> float:
    if "FLEXIBLE" in (me, other):
        return 1.0
    if me != other:
        return 0.0
    return 1.0 if me == "ONLINE" or same_campus else 0.2


def preferences(me: Facts, other: Facts) -> Component:
    """60% how you meet, 40% how much time you give."""
    parts, reasons = [], []
    same_campus = me.institution is not None and me.institution == other.institution
    if me.mode and other.mode:
        fit = mode_fit(me.mode, other.mode, same_campus)
        parts.append((0.6, fit))
        if fit == 1.0 and other.mode != "FLEXIBLE":
            reasons.append(f"Prefers to meet {'online' if other.mode == 'ONLINE' else 'in person'}")
    if me.commitment and other.commitment:
        gap = abs(COMMITMENT_ORDER.index(me.commitment) - COMMITMENT_ORDER.index(other.commitment))
        parts.append((0.4, [1.0, 0.5, 0.0][gap]))
        if gap == 0:
            reasons.append("Gives a similar amount of time each week")
    if same_campus:
        reasons.append("Studies at your college")
    if not parts:
        return Component(NEUTRAL, (*reasons, "Collaboration preferences are not set yet"))
    weight = sum(w for w, _ in parts)
    return Component(100 * sum(w * v for w, v in parts) / weight, tuple(reasons))


# --- Complete matches ------------------------------------------------------
def learning_match(me: Facts, other: Facts, names: dict) -> Result:
    skill, reciprocal = learning_skills(me, other, names)
    return Result(skill, shared_goals(me, other), availability(me, other), preferences(me, other), reciprocal)
