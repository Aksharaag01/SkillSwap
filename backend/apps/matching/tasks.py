from celery import shared_task

from . import services


@shared_task
def refresh_matches(profile_id):
    """Runs after a change. Several quick changes queue several tasks, and only the first does work."""
    from apps.profiles.models import StudentProfile

    if StudentProfile.objects.filter(pk=profile_id, matches_stale=True).exists():
        services.refresh(profile_id)


@shared_task
def refresh_stale_matches():
    """Safety net for tasks lost while the worker or Redis was down."""
    from apps.profiles.models import StudentProfile

    for profile_id in StudentProfile.objects.filter(matches_stale=True).values_list("pk", flat=True)[:1000]:
        services.refresh(profile_id)
