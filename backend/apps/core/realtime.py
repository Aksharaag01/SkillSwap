"""Push events to a user's open browsers."""

import logging

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import transaction

logger = logging.getLogger(__name__)


def user_group(user_id) -> str:
    return f"user_{user_id}"


def push(user_id, event: dict) -> None:
    """Send after commit. A real-time failure must never fail the request."""

    def send():
        try:
            async_to_sync(get_channel_layer().group_send)(
                user_group(user_id), {"type": "client.event", "event": event}
            )
        except Exception:
            logger.exception("Could not push a real-time event")

    transaction.on_commit(send)


def disconnect(user_id) -> None:
    def send():
        try:
            async_to_sync(get_channel_layer().group_send)(user_group(user_id), {"type": "client.disconnect"})
        except Exception:
            logger.exception("Could not close sockets")

    transaction.on_commit(send)
