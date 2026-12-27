import logging
from uuid import UUID

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer

from apps.accounts.models import User
from apps.core.exceptions import DomainError
from apps.core.realtime import user_group

from . import services
from .models import ConversationMember

logger = logging.getLogger(__name__)

CLOSE_UNAUTHENTICATED = 4401
MAX_FRAME = 20_000


class AppConsumer(AsyncJsonWebsocketConsumer):
    """One socket per browser, for chat and notifications. Protocol: docs/06-api.md."""

    group = None

    async def connect(self):
        user = self.scope["user"]
        # Accept first, so that the browser receives the close code.
        await self.accept()
        if not user.is_authenticated or not user.is_active:
            await self.close(code=CLOSE_UNAUTHENTICATED)
            return
        self.group = user_group(user.pk)
        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.send_json({"type": "ready"})

    async def disconnect(self, code):
        if self.group:
            await self.channel_layer.group_discard(self.group, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None, **kwargs):
        if not self.group:
            return
        if not text_data or len(text_data) > MAX_FRAME:
            await self.send_error("invalid", "This message is not valid.")
            return
        try:
            content = await self.decode_json(text_data)
        except ValueError:
            content = None
        if not isinstance(content, dict):
            await self.send_error("invalid", "This message is not valid.")
            return
        await self.receive_json(content)

    async def receive_json(self, content, **kwargs):
        client_id = str(content.get("client_id", ""))[:64]
        try:
            await self.handle(content, client_id)
        except DomainError as exc:
            await self.send_error(exc.code, exc.message, client_id)
        except (ConversationMember.DoesNotExist, ValueError, TypeError):
            await self.send_error("not_found", "This conversation was not found.", client_id)
        except Exception:
            logger.exception("Socket action failed")
            await self.send_error("server_error", "Something went wrong. Try again.", client_id)

    async def handle(self, content, client_id):
        kind = content.get("type")
        if kind == "ping":
            await self.send_json({"type": "pong"})
            return
        if kind not in ("message.send", "conversation.read", "typing"):
            await self.send_error("invalid", "Unknown message type.", client_id)
            return
        conversation = UUID(str(content.get("conversation")))
        await self.run_service(kind, conversation, content.get("body"), client_id)

    @database_sync_to_async
    def run_service(self, kind, conversation, body, client_id):
        # Reload the user, because a suspension must apply to sockets that are already open.
        user = User.objects.filter(
            pk=self.scope["user"].pk, is_active=True, email_verified_at__isnull=False
        ).first()
        if not user:
            raise DomainError("not_allowed", "Your account cannot send messages.")
        if kind == "message.send":
            services.send_message(user, conversation, body, client_id)
        elif kind == "conversation.read":
            services.mark_read(user, conversation)
        else:
            services.typing(user, conversation)

    async def send_error(self, code, message, client_id=""):
        await self.send_json({"type": "error", "code": code, "message": message, "client_id": client_id})

    # Handlers for channel layer events sent by core.realtime.
    async def client_event(self, event):
        await self.send_json(event["event"])

    async def client_disconnect(self, event):
        await self.close(code=CLOSE_UNAUTHENTICATED)
