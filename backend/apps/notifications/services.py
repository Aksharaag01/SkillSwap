from django.db import transaction
from django.utils import timezone

from apps.core.realtime import push

from .models import Notification
from .tasks import send_email


def unread_count(user) -> int:
    return Notification.objects.filter(user=user, read_at__isnull=True).count()


@transaction.atomic
def notify(user, kind, title, *, body="", link="", group_key="", email=False) -> Notification:
    """Create a notification, push it to open browsers and optionally email it.

    With a group_key, an unread notification for the same key is updated instead of repeated.
    """
    from .serializers import NotificationSerializer

    values = {"kind": kind, "title": title[:200], "body": body[:300], "link": link}
    notification = None
    if group_key:
        updated = Notification.objects.filter(user=user, group_key=group_key, read_at__isnull=True)
        if updated.update(**values, created_at=timezone.now()):
            notification = updated.first()
    if notification is None:
        notification = Notification.objects.create(user=user, group_key=group_key, **values)

    push(
        user.pk,
        {
            "type": "notification.new",
            "notification": NotificationSerializer(notification).data,
            "unread_count": unread_count(user),
        },
    )
    if email and user.email_verified_at and wants_email(user):
        queue_email(user.email, title, [body] if body else [], link=link)
    return notification


def wants_email(user) -> bool:
    profile = getattr(user, "profile", None)
    return profile.email_notifications if profile else True


def queue_email(to, subject, paragraphs, *, link="", link_label="Open SkillSwap"):
    transaction.on_commit(lambda: send_email.delay(to, subject, paragraphs, link, link_label))


def mark_read(user, **filters) -> int:
    return Notification.objects.filter(user=user, read_at__isnull=True, **filters).update(
        read_at=timezone.now()
    )
