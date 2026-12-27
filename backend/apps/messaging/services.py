"""Chat rules. The REST API and the WebSocket consumer both call these functions."""

import time
from datetime import UTC, datetime

from django.conf import settings
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.db.models import Count, F, OuterRef, Subquery, Value
from django.db.models.functions import Coalesce
from django.utils import timezone

from apps.accounts.serializers import PERSON_RELATED
from apps.core.exceptions import DomainError, InvalidInput
from apps.core.realtime import push
from apps.notifications.models import Notification
from apps.notifications.services import mark_read as mark_notifications_read
from apps.notifications.services import notify, unread_count

from .models import Conversation, ConversationMember, Message


def _check_contact(user, other):
    from apps.collaboration.services import check_can_contact

    check_can_contact(user, other)


def get_or_create_direct(a, b) -> Conversation:
    key = Conversation.key_for(a, b)
    try:
        with transaction.atomic():
            conversation, created = Conversation.objects.get_or_create(direct_key=key)
            if created:
                ConversationMember.objects.bulk_create(
                    [ConversationMember(conversation=conversation, user=user) for user in (a, b)]
                )
    except IntegrityError:
        conversation = Conversation.objects.get(direct_key=key)
    return conversation


def open_direct(user, other) -> Conversation:
    _check_contact(user, other)
    return get_or_create_direct(user, other)


NEVER = datetime(1970, 1, 1, tzinfo=UTC)


def _unread_messages(user):
    """Unread messages per conversation, as a queryset annotation."""
    newer = Message.objects.filter(
        conversation=OuterRef("pk"), created_at__gt=OuterRef("my_last_read_at")
    ).exclude(sender=user)
    counted = newer.order_by().values("conversation").annotate(n=Count("pk")).values("n")
    return Coalesce(Subquery(counted), 0)


def conversations(user):
    """The user's conversations, most recent first, with `unread` counts."""
    mine = ConversationMember.objects.filter(conversation=OuterRef("pk"), user=user)
    return (
        Conversation.objects.filter(members__user=user)
        .annotate(my_last_read_at=Coalesce(Subquery(mine.values("last_read_at")[:1]), Value(NEVER)))
        .annotate(unread=_unread_messages(user))
        .prefetch_related(*[f"members__user__{path}" for path in PERSON_RELATED])
        .order_by(F("last_message_at").desc(nulls_last=True), "-created_at")
    )


def last_messages(conversation_list) -> dict:
    ids = [c.pk for c in conversation_list]
    newest = Message.objects.filter(conversation__in=ids).order_by("conversation", "-created_at")
    return {m.conversation_id: m for m in newest.distinct("conversation")}


def unread_total(user) -> int:
    return sum(conversations(user).order_by().values_list("unread", flat=True))


def membership(user, conversation_id) -> ConversationMember:
    """Raises DoesNotExist for anyone who is not a member."""
    return ConversationMember.objects.select_related("conversation").get(
        conversation=conversation_id, user=user
    )


def _check_rate(user):
    limit, seconds = settings.MESSAGE_RATE
    key = f"message-rate:{user.pk}:{int(time.time() // seconds)}"
    cache.add(key, 0, seconds * 2)
    if cache.incr(key) > limit:
        raise DomainError("rate_limited", "You are sending messages too quickly. Wait a few seconds.", 429)


def clean_body(body) -> str:
    # PostgreSQL text cannot hold NUL characters.
    body = body.replace("\x00", "").strip() if isinstance(body, str) else ""
    if not body:
        raise InvalidInput("body", "Write a message first.")
    if len(body) > settings.MESSAGE_MAX_LENGTH:
        raise InvalidInput("body", f"A message can have up to {settings.MESSAGE_MAX_LENGTH} characters.")
    return body


def send_message(user, conversation_id, body, client_id="") -> Message:
    """`client_id` is echoed back, so a browser can match the reply to what it sent."""
    from .serializers import MessageSerializer

    member = membership(user, conversation_id)
    conversation = member.conversation
    body = clean_body(body)
    _check_rate(user)
    others = [m.user for m in conversation.members.exclude(user=user).select_related("user__profile")]
    for other in others:
        _check_contact(user, other)

    with transaction.atomic():
        message = Message.objects.create(conversation=conversation, sender=user, body=body)
        conversation.last_message_at = message.created_at
        conversation.save(update_fields=["last_message_at", "updated_at"])
        ConversationMember.objects.filter(pk=member.pk).update(last_read_at=message.created_at)
        event = {"type": "message.new", "message": MessageSerializer(message).data}
        push(user.pk, {**event, "client_id": str(client_id)[:64]})
        for other in others:
            push(other.pk, event)
            notify(
                other,
                Notification.Kind.MESSAGE,
                f"New message from {user.full_name}",
                body=body[:140],
                link=f"/messages/{conversation.pk}",
                group_key=f"conversation:{conversation.pk}",
            )
    return message


@transaction.atomic
def mark_read(user, conversation_id):
    member = membership(user, conversation_id)
    member.last_read_at = timezone.now()
    member.save(update_fields=["last_read_at", "updated_at"])
    mark_notifications_read(user, group_key=f"conversation:{conversation_id}")
    event = {
        "type": "conversation.read",
        "conversation": str(conversation_id),
        "user": str(user.pk),
        "last_read_at": member.last_read_at.isoformat(),
    }
    for user_id in member.conversation.members.values_list("user", flat=True):
        # The reader's own browsers also get the new badge number.
        extra = {"unread_count": unread_count(user)} if user_id == user.pk else {}
        push(user_id, {**event, **extra})


def typing(user, conversation_id):
    member = membership(user, conversation_id)
    for user_id in member.conversation.members.exclude(user=user).values_list("user", flat=True):
        push(user_id, {"type": "typing", "conversation": str(conversation_id), "user": str(user.pk)})
