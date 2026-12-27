from datetime import timedelta

import pytest
from django.core import mail
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.accounts.services import block_user
from apps.collaboration.models import CollaborationRequest, LearningSession
from apps.collaboration.tasks import send_session_reminders
from apps.messaging.models import Conversation
from apps.notifications.models import Notification

pytestmark = pytest.mark.django_db


@pytest.fixture
def pair(student):
    return (
        student("Asha", offers={"Python": 3}, wants={"React": 2}),
        student("Bala", offers={"React": 3}, wants={"Python": 2}),
    )


def ask(client, to, skill, kind="LEARN", **extra):
    return client.post(
        "/requests/", {"recipient_id": str(to.pk), "kind": kind, "skill_id": str(skill("React").pk), **extra}
    )


def test_request_accept_flow(client_for, pair, skill, commit):
    asha, bala = pair
    with commit():
        sent = ask(
            client_for(asha), bala, skill, "SWAP", offered_skill_id=str(skill("Python").pk), message="Hi"
        )
    assert sent.status_code == 201 and sent.data["status"] == "PENDING"
    assert mail.outbox[0].to == [bala.email] and asha.email not in mail.outbox[0].body
    theirs = client_for(bala)
    assert theirs.get("/requests/?status=PENDING").data["count"] == 1
    assert theirs.get(f"/students/{asha.profile.handle}/").data["relationship"]["status"] == "RECEIVED"
    accepted = theirs.post(f"/requests/{sent.data['id']}/accept/")
    assert accepted.data["status"] == "ACCEPTED"
    assert Conversation.objects.count() == 1
    assert Notification.objects.filter(user=asha, kind="REQUEST_ACCEPTED").exists()
    assert theirs.post(f"/requests/{sent.data['id']}/reject/").data["error"]["code"] == "not_pending"
    assert client_for(asha).get("/requests/?box=sent&status=HISTORY").data["count"] == 1
    assert ask(client_for(asha), bala, skill).data["error"]["code"] == "already_connected"


def test_only_the_right_person_can_respond(client_for, pair, student, skill):
    asha, bala = pair
    pk = ask(client_for(asha), bala, skill).data["id"]
    outsider = student("Outsider")
    for user, action in (
        (asha, "accept"),
        (asha, "reject"),
        (bala, "cancel"),
        (outsider, "accept"),
        (outsider, "cancel"),
    ):
        assert client_for(user).post(f"/requests/{pk}/{action}/").status_code == 404
    assert client_for(outsider).get("/requests/").data["count"] == 0
    assert client_for(asha).post(f"/requests/{pk}/cancel/").data["status"] == "CANCELLED"


def test_duplicates_are_refused_in_both_directions(client_for, pair, skill):
    asha, bala = pair
    ask(client_for(asha), bala, skill)
    assert ask(client_for(asha), bala, skill).data["error"]["code"] == "duplicate_request"
    back = client_for(bala).post("/requests/", {"recipient_id": str(asha.pk), "kind": "TEAM_UP"})
    assert back.data["error"]["code"] == "reverse_request"
    with pytest.raises(IntegrityError), transaction.atomic():  # The database agrees.
        CollaborationRequest.objects.create(sender=bala, recipient=asha, kind="TEAM_UP")


def test_request_rules(client_for, pair, skill, student):
    asha, bala = pair
    client = client_for(asha)
    java = client.post(
        "/requests/", {"recipient_id": str(bala.pk), "kind": "LEARN", "skill_id": str(skill("Java").pk)}
    )
    assert java.status_code == 400
    assert ask(client, bala, skill, "SWAP").status_code == 400  # No skill offered in return.
    assert ask(client, asha, skill).status_code == 404
    hidden = student("Hidden", onboarded=False)
    assert client.post("/requests/", {"recipient_id": str(hidden.pk), "kind": "TEAM_UP"}).status_code == 404


def test_cannot_ask_again_right_after_a_rejection(client_for, pair, skill):
    asha, bala = pair
    pk = ask(client_for(asha), bala, skill).data["id"]
    client_for(bala).post(f"/requests/{pk}/reject/")
    assert ask(client_for(asha), bala, skill).data["error"]["code"] == "recently_declined"
    CollaborationRequest.objects.update(responded_at=timezone.now() - timedelta(days=8))
    assert ask(client_for(asha), bala, skill).status_code == 201


def test_blocking_cancels_pending_requests(client_for, pair, skill):
    asha, bala = pair
    ask(client_for(asha), bala, skill)
    block_user(bala, asha)
    assert CollaborationRequest.objects.get().status == "CANCELLED"
    assert ask(client_for(asha), bala, skill).status_code == 404


# --- Sessions --------------------------------------------------------------
def times(hours=24, length=1):
    start = timezone.now() + timedelta(hours=hours)
    return {"starts_at": start.isoformat(), "ends_at": (start + timedelta(hours=length)).isoformat()}


@pytest.fixture
def propose(client_for, pair, skill):
    def make(when=None, user=None, partner=None):
        asha, bala = pair
        return client_for(user or asha).post(
            "/sessions/",
            {
                "partner_id": str((partner or bala).pk),
                "skill_id": str(skill("React").pk),
                "topic": "Hooks",
                "teaching": "THEM",
                **(when or times()),
            },
        )

    return make


def test_session_needs_a_connection(propose):
    assert propose().data["error"]["code"] == "not_connected"


def test_session_lifecycle(client_for, pair, connect, propose):
    asha, bala = pair
    connect(asha, bala)
    mine, theirs = client_for(asha), client_for(bala)
    pk = propose().data["id"]
    assert mine.post(f"/sessions/{pk}/accept/").data["error"]["code"] == "not_your_turn"
    assert theirs.get("/sessions/?tab=proposals").data["results"][0]["teaching"] == "ME"
    assert theirs.post(f"/sessions/{pk}/accept/").data["status"] == "ACCEPTED"
    assert mine.get("/sessions/?tab=upcoming").data["count"] == 1

    moved = theirs.post(f"/sessions/{pk}/reschedule/", times(48))
    assert moved.data["status"] == "PROPOSED"
    assert theirs.post(f"/sessions/{pk}/accept/").status_code == 403
    assert mine.post(f"/sessions/{pk}/accept/").status_code == 200

    assert mine.post(f"/sessions/{pk}/confirm/").data["error"]["code"] == "not_finished"
    now = timezone.now()
    LearningSession.objects.update(starts_at=now - timedelta(hours=2), ends_at=now - timedelta(hours=1))
    assert mine.get("/sessions/?tab=to_confirm").data["count"] == 1
    first = mine.post(f"/sessions/{pk}/confirm/")
    assert first.data["status"] == "ACCEPTED" and first.data["confirmed_by_me"]
    assert mine.post(f"/sessions/{pk}/confirm/").data["error"]["code"] == "already_confirmed"
    assert theirs.post(f"/sessions/{pk}/cancel/").data["error"]["code"] == "already_confirmed"
    assert theirs.post(f"/sessions/{pk}/confirm/").data["status"] == "COMPLETED"
    asha.profile.refresh_from_db()
    assert asha.profile.reputation_score == 3


@pytest.mark.parametrize("when", [times(-1), times(1, -1), times(1, 0.1), times(1, 9), times(24 * 200)])
def test_invalid_times(pair, connect, propose, when):
    connect(*pair)
    assert propose(when).status_code == 400


def test_conflicts(client_for, pair, connect, propose, student):
    asha, bala = pair
    carl = student("Carl", offers={"React": 2})
    connect(asha, bala)
    connect(asha, carl)
    first, second = propose(times(24)).data["id"], propose(times(24.5), partner=carl).data["id"]
    client_for(bala).post(f"/sessions/{first}/accept/")
    # The second proposal was fine when it was sent. Accepting it now would double-book Asha.
    assert client_for(carl).post(f"/sessions/{second}/accept/").data["error"]["code"] == "time_conflict"
    assert propose(times(24)).data["error"]["code"] == "time_conflict"
    assert propose(times(25.1)).status_code == 201


def test_outsiders_cannot_touch_a_session(client_for, pair, connect, propose, student):
    connect(*pair)
    pk = propose().data["id"]
    outsider = client_for(student("Outsider"))
    for action in ("accept", "reject", "cancel", "confirm"):
        assert outsider.post(f"/sessions/{pk}/{action}/").status_code == 404
    assert outsider.post(f"/sessions/{pk}/reschedule/", times(30)).status_code == 404
    assert outsider.get("/sessions/?tab=all").data["count"] == 0


def test_reminders_are_sent_once(pair, past_session):
    asha, bala = pair
    past_session(asha, bala, ends_at=timezone.now() + timedelta(minutes=90))
    assert send_session_reminders() == 1
    assert send_session_reminders() == 0
    assert Notification.objects.filter(kind="SESSION_REMINDER").count() == 2
