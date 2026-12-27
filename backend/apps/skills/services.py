import random
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from apps.core.exceptions import DomainError, InvalidInput

from .models import AssessmentAttempt, AssessmentQuestion, StudentSkill

QUESTIONS_PER_ATTEMPT = 5
PASS_PERCENT = 80
ATTEMPT_DURATION = timedelta(minutes=10)
SUBMIT_GRACE = timedelta(seconds=20)
RETRY_AFTER = timedelta(hours=24)
MAX_SKILLS_PER_KIND = 25


@transaction.atomic
def add_skill(profile, *, skill, kind, **fields) -> StudentSkill:
    from apps.profiles.services import mark_stale

    # The profile lock makes the count check safe against parallel requests.
    type(profile).objects.select_for_update().get(pk=profile.pk)
    existing = profile.skills.filter(kind=kind)
    if existing.filter(skill=skill).exists():
        raise InvalidInput("skill_id", f"{skill.name} is already in this list.")
    if existing.count() >= MAX_SKILLS_PER_KIND:
        raise InvalidInput("skill_id", f"You can list up to {MAX_SKILLS_PER_KIND} skills here.")
    if kind == StudentSkill.Kind.WANTED:
        fields["evidence_url"] = ""
    student_skill = StudentSkill.objects.create(student=profile, skill=skill, kind=kind, **fields)
    mark_stale(profile)
    return student_skill


@transaction.atomic
def update_skill(student_skill, **fields) -> StudentSkill:
    from apps.profiles.services import mark_stale

    for name, value in fields.items():
        setattr(student_skill, name, value)
    student_skill.save()
    mark_stale(student_skill.student)
    return student_skill


@transaction.atomic
def remove_skill(student_skill):
    from apps.profiles.services import mark_stale

    profile = student_skill.student
    student_skill.delete()
    mark_stale(profile)


# --- Assessments -----------------------------------------------------------
def assessable_skill_ids():
    from django.db.models import Count

    return set(
        AssessmentQuestion.objects.values("skill")
        .annotate(n=Count("id"))
        .filter(n__gte=QUESTIONS_PER_ATTEMPT)
        .values_list("skill", flat=True)
    )


def _passed(profile, skill):
    return AssessmentAttempt.objects.filter(student=profile, skill=skill, passed=True).exists()


@transaction.atomic
def start_assessment(profile, skill) -> tuple[AssessmentAttempt, list[AssessmentQuestion]]:
    """Start an attempt, or return the one in progress. Reloading never gives new questions."""
    type(profile).objects.select_for_update().get(pk=profile.pk)
    if not profile.skills.filter(skill=skill, kind=StudentSkill.Kind.OFFERED).exists():
        raise DomainError("skill_not_offered", "Add this skill to the skills you can teach first.")
    if _passed(profile, skill):
        raise DomainError("already_passed", "You already passed this assessment.")
    now = timezone.now()
    last = AssessmentAttempt.objects.filter(student=profile, skill=skill).first()
    if last and not last.submitted_at and last.expires_at > now:
        questions = AssessmentQuestion.objects.in_bulk(last.question_ids)
        return last, [questions[pk] for pk in last.question_ids if pk in questions]
    if last and last.created_at + RETRY_AFTER > now:
        hours = max(1, round((last.created_at + RETRY_AFTER - now).total_seconds() / 3600))
        raise DomainError("retry_later", f"You can try this assessment again in about {hours} hours.")
    pool = list(skill.questions.all())
    if len(pool) < QUESTIONS_PER_ATTEMPT:
        raise DomainError("no_assessment", "There is no assessment for this skill yet.", 404)
    chosen = random.SystemRandom().sample(pool, QUESTIONS_PER_ATTEMPT)
    attempt = AssessmentAttempt.objects.create(
        student=profile, skill=skill, question_ids=[q.pk for q in chosen], expires_at=now + ATTEMPT_DURATION
    )
    return attempt, chosen


@transaction.atomic
def submit_assessment(profile, skill, answers: dict) -> AssessmentAttempt:
    """`answers` maps a question id to the chosen option index. Missing answers are wrong."""
    from apps.reputation.services import refresh_score

    attempt = (
        AssessmentAttempt.objects.select_for_update()
        .filter(student=profile, skill=skill, submitted_at__isnull=True)
        .first()
    )
    now = timezone.now()
    if not attempt:
        raise DomainError("no_attempt", "Start the assessment first.")
    if now > attempt.expires_at + SUBMIT_GRACE:
        raise DomainError("attempt_expired", "Time ran out for this attempt.")
    questions = AssessmentQuestion.objects.in_bulk(attempt.question_ids)
    correct = sum(answers.get(str(pk)) == q.correct_option for pk, q in questions.items())
    attempt.score = round(100 * correct / len(attempt.question_ids))
    attempt.passed = attempt.score >= PASS_PERCENT
    attempt.submitted_at = now
    attempt.save()
    if attempt.passed:
        refresh_score(profile.user)
    return attempt
