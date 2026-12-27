from datetime import timedelta

from celery import shared_task
from django.db import transaction
from django.utils import timezone

from apps.notifications.models import Notification
from apps.notifications.services import notify

from .models import LearningSession
from .services import describe_time

REMIND_BEFORE = timedelta(minutes=60)


@shared_task
def send_session_reminders() -> int:
    """Remind both people once, up to an hour before a scheduled session."""
    now = timezone.now()
    due = LearningSession.objects.filter(
        status=LearningSession.Status.ACCEPTED,
        reminder_sent_at__isnull=True,
        starts_at__gt=now,
        starts_at__lte=now + REMIND_BEFORE,
    ).values_list("pk", flat=True)
    sent = 0
    for pk in list(due):
        with transaction.atomic():
            session = (
                LearningSession.objects.select_for_update(of=("self",), skip_locked=True)
                .select_related("organizer", "partner")
                .filter(pk=pk, reminder_sent_at__isnull=True, status=LearningSession.Status.ACCEPTED)
                .first()
            )
            if not session:
                continue
            session.reminder_sent_at = now
            session.save(update_fields=["reminder_sent_at", "updated_at"])
            for person in (session.organizer, session.partner):
                notify(
                    person,
                    Notification.Kind.SESSION_REMINDER,
                    f"Starting soon: {session.topic}",
                    body=f"{describe_time(session)} with {session.other(person).full_name}",
                    link="/sessions",
                    email=True,
                )
            sent += 1
    return sent
