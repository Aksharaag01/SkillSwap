import pytest
from asgiref.sync import sync_to_async
from channels.testing import WebsocketCommunicator
from django.test import Client as DjangoClient

from apps.accounts.services import block_user
from apps.messaging.models import Message
from apps.messaging.services import get_or_create_direct
from apps.moderation.services import suspend_user
from apps.notifications.models import Notification
from config.asgi import application


@pytest.fixture
def chat(student, connect):
    asha, bala = student("Asha"), student("Bala")
    connect(asha, bala)
    return asha, bala, get_or_create_direct(asha, bala)


@pytest.mark.django_db
def test_open_needs_a_connection(client_for, student, connect):
    asha, bala = student("Asha"), student("Bala")
    client = client_for(asha)
    assert client.post("/conversations/", {"user_id": str(bala.pk)}).data["error"]["code"] == "not_connected"
    connect(asha, bala)
    first = client.post("/conversations/", {"user_id": str(bala.pk)}).data["id"]
    second = client_for(bala).post("/conversations/", {"user_id": str(asha.pk)}).data["id"]
    assert first == second


@pytest.mark.django_db
def test_history_unread_and_read(client_for, chat):
    asha, bala, conversation = chat
    mine, theirs = client_for(asha), client_for(bala)
    path = f"/conversations/{conversation.pk}/"
    for n in range(3):
        assert mine.post(path + "messages/", {"body": f"Message {n}"}).status_code == 201
    row = theirs.get("/conversations/").data["results"][0]
    assert row["unread"] == 3 and row["last_message"]["body"] == "Message 2"
    assert row["other"]["full_name"] == "Asha"
    assert mine.get("/conversations/").data["results"][0]["unread"] == 0
    assert theirs.get("/conversations/unread-count/").data == {"unread": 3}
    # Many messages make one notification.
    assert Notification.objects.filter(user=bala, kind="MESSAGE").count() == 1
    assert theirs.post(path + "read/").status_code == 204
    assert theirs.get("/conversations/unread-count/").data == {"unread": 0}
    assert not Notification.objects.filter(user=bala, read_at__isnull=True).exists()
    assert mine.get("/conversations/").data["results"][0]["other_last_read_at"]


@pytest.mark.django_db
def test_history_pages(client_for, chat):
    asha, _, conversation = chat
    Message.objects.bulk_create(
        Message(conversation=conversation, sender=asha, body=str(n)) for n in range(35)
    )
    client = client_for(asha)
    path = f"/conversations/{conversation.pk}/messages/"
    first = client.get(path).data
    second = client.get(f"{path}?cursor={first['next_cursor']}").data
    assert len(first["results"]) == 30 and len(second["results"]) == 5 and second["next_cursor"] is None


@pytest.mark.django_db
def test_outsiders_get_nothing(client_for, chat, student):
    asha, _, conversation = chat
    client_for(asha).post(f"/conversations/{conversation.pk}/messages/", {"body": "secret"})
    outsider = client_for(student("Outsider"))
    path = f"/conversations/{conversation.pk}/"
    assert outsider.get(path).status_code == 404
    assert outsider.get(path + "messages/").status_code == 404
    assert outsider.post(path + "messages/", {"body": "hi"}).status_code == 404
    assert outsider.post(path + "read/").status_code == 404
    assert outsider.get("/conversations/").data["count"] == 0


@pytest.mark.django_db
def test_validation_block_and_rate_limit(client_for, chat):
    asha, bala, conversation = chat
    client = client_for(asha)
    path = f"/conversations/{conversation.pk}/messages/"
    for body in ("", "   ", "x" * 4001):
        assert client.post(path, {"body": body}).status_code == 400
    codes = [client.post(path, {"body": "hi"}).status_code for _ in range(45)]
    assert codes[0] == 201 and 429 in codes
    block_user(bala, asha)
    assert client_for(bala).post(path, {"body": "hi"}).data["error"]["code"] == "blocked"


# --- WebSocket -------------------------------------------------------------
async def open_socket(user=None):
    headers = [(b"origin", b"http://localhost:5173")]
    if user:
        client = DjangoClient()
        await sync_to_async(client.force_login)(user)
        headers.append((b"cookie", f"sessionid={client.cookies['sessionid'].value}".encode()))
    socket = WebsocketCommunicator(application, "/ws/", headers=headers)
    assert (await socket.connect())[0]
    return socket


async def ready(user):
    socket = await open_socket(user)
    assert await socket.receive_json_from() == {"type": "ready"}
    return socket


async def next_of(socket, kind):
    for _ in range(6):
        event = await socket.receive_json_from(timeout=3)
        if event["type"] == kind:
            return event
    raise AssertionError(f"No {kind} event arrived")


@pytest.mark.django_db(transaction=True)
async def test_socket_refuses_anonymous_visitors():
    socket = await open_socket()
    assert (await socket.receive_output())["code"] == 4401


@pytest.mark.django_db(transaction=True)
async def test_socket_delivers_messages_read_state_and_typing(student, connect):
    asha = await sync_to_async(student)("Asha")
    bala = await sync_to_async(student)("Bala")
    await sync_to_async(connect)(asha, bala)
    conversation = await sync_to_async(get_or_create_direct)(asha, bala)
    a, b = await ready(asha), await ready(bala)
    target = {"conversation": str(conversation.pk)}

    await a.send_json_to({"type": "message.send", "body": " Hello ", "client_id": "c1", **target})
    echo, delivered = await next_of(a, "message.new"), await next_of(b, "message.new")
    assert echo["client_id"] == "c1" and delivered["message"]["body"] == "Hello"
    assert "client_id" not in delivered
    assert (await next_of(b, "notification.new"))["unread_count"] == 1

    await b.send_json_to({"type": "conversation.read", **target})
    assert (await next_of(a, "conversation.read"))["user"] == str(bala.pk)
    await b.send_json_to({"type": "typing", **target})
    assert (await next_of(a, "typing"))["user"] == str(bala.pk)
    await a.disconnect()
    await b.disconnect()


@pytest.mark.django_db(transaction=True)
async def test_socket_refuses_outsiders_and_bad_input(student, connect):
    asha = await sync_to_async(student)("Asha")
    bala = await sync_to_async(student)("Bala")
    outsider = await sync_to_async(student)("Outsider")
    conversation = await sync_to_async(get_or_create_direct)(asha, bala)
    socket = await ready(outsider)
    await socket.send_json_to({"type": "message.send", "conversation": str(conversation.pk), "body": "hi"})
    assert (await socket.receive_json_from())["code"] == "not_found"
    for text in ("not json", "[]", '{"type":"message.send"}', '{"type":"nope"}', "x" * 30_000):
        await socket.send_to(text_data=text)
        assert (await socket.receive_json_from())["type"] == "error"
    assert await sync_to_async(Message.objects.count)() == 0
    await socket.disconnect()


@pytest.mark.django_db(transaction=True)
async def test_suspension_closes_open_sockets(student, admin):
    asha = await sync_to_async(student)("Asha")
    socket = await ready(asha)
    await sync_to_async(suspend_user)(admin, asha, reason="Spam")
    assert (await socket.receive_output(timeout=3))["code"] == 4401


@pytest.mark.django_db(transaction=True)
async def test_foreign_origin_is_refused(settings):
    from channels.security.websocket import OriginValidator

    validator = OriginValidator(
        application.application_mapping["websocket"].application, ["https://skillswap.example"]
    )
    socket = WebsocketCommunicator(validator, "/ws/", headers=[(b"origin", b"https://evil.example")])
    assert (await socket.connect())[0] is False
