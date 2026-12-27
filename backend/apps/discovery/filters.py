from django.db.models import Exists, OuterRef, Q

from apps.skills.models import StudentSkill

FILTER_PARAMETERS = {
    "q": "Search in name, bio and skills",
    "skill": "Skill id the student offers",
    "wants": "Skill id the student wants to learn",
    "level": "Minimum level of the offered skill, 1 to 4",
    "college": "Institution id",
    "department": "Department id",
}


def parse_uuid(value):
    from uuid import UUID

    from apps.core.exceptions import InvalidInput

    try:
        return UUID(value)
    except ValueError as exc:
        raise InvalidInput("filter", "This filter value is not valid.") from exc


def filter_students(queryset, params):
    """Shared by student search and match lists. `queryset` holds StudentProfile rows."""
    skills = StudentSkill.objects.filter(student=OuterRef("pk"))
    if query := params.get("q", "").strip():
        queryset = queryset.filter(
            Q(user__full_name__icontains=query)
            | Q(bio__icontains=query)
            | Exists(skills.filter(skill__name__icontains=query))
        )
    level = params.get("level", "")
    offered = skills.filter(kind=StudentSkill.Kind.OFFERED)
    if level in ("1", "2", "3", "4"):
        offered = offered.filter(proficiency__gte=int(level))
    if skill := params.get("skill"):
        queryset = queryset.filter(Exists(offered.filter(skill=parse_uuid(skill))))
    elif level:
        queryset = queryset.filter(Exists(offered))
    if wants := params.get("wants"):
        queryset = queryset.filter(
            Exists(skills.filter(kind=StudentSkill.Kind.WANTED, skill=parse_uuid(wants)))
        )
    if college := params.get("college"):
        queryset = queryset.filter(institution=parse_uuid(college))
    if department := params.get("department"):
        queryset = queryset.filter(department=parse_uuid(department))
    return queryset
