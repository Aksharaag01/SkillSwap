import re

import pytest
from django.core import mail

from apps.accounts.models import Block, User
from apps.moderation.models import PlatformSettings
from tests.conftest import PASSWORD

pytestmark = pytest.mark.django_db
NEW = {"full_name": "Asha Rao", "email": "Asha@Example.com", "password": PASSWORD}


def link_token(message, name="token"):
    return re.search(rf"{name}=([^&\s]+)", message.body).group(1)


def test_register_creates_profile_logs_in_and_sends_email(client_for, commit):
    client = client_for()
    with commit():
        response = client.post("/auth/register/", NEW)
    assert response.status_code == 201
    assert response.data["email"] == "asha@example.com"
    assert response.data["email_verified"] is False
    user = User.objects.get()
    assert user.role == "STUDENT" and user.profile.portfolio and user.password != PASSWORD
    assert client.get("/auth/me/").status_code == 200
    assert mail.outbox[0].to == ["asha@example.com"]


def test_email_verification_and_automatic_college_verification(client_for, commit, college):
    client = client_for()
    with commit():
        client.post("/auth/register/", {**NEW, "email": "asha@cse.test.ac.in"})
    token = link_token(mail.outbox[0])
    assert client.post("/auth/verify-email/", {"token": token + "x"}).status_code == 400
    assert client.post("/auth/verify-email/", {"token": token}).status_code == 204
    profile = User.objects.get().profile
    assert profile.institution == college and profile.college_verified_at


def test_lookalike_domain_is_not_verified(client_for, commit, college):
    client = client_for()
    with commit():
        client.post("/auth/register/", {**NEW, "email": "asha@eviltest.ac.in"})
    client.post("/auth/verify-email/", {"token": link_token(mail.outbox[0])})
    assert User.objects.get().profile.college_verified_at is None


@pytest.mark.parametrize(
    "change",
    [
        {"password": "short"},
        {"password": "1234567890123"},
        {"password": "password1234567890"[:11]},
        {"email": "nope"},
        {"full_name": ""},
    ],
)
def test_register_rejects_bad_input(client_for, change):
    response = client_for().post("/auth/register/", {**NEW, **change})
    if change.get("password") == "password123":
        assert response.status_code == 400
    assert response.status_code == 400 and response.data["error"]["fields"]


def test_register_rejects_duplicate_email_in_any_case(client_for, student):
    user = student("Asha")
    response = client_for().post("/auth/register/", {**NEW, "email": user.email.upper()})
    assert response.status_code == 400 and "email" in response.data["error"]["fields"]


def test_role_cannot_be_chosen_at_registration(client_for):
    client_for().post("/auth/register/", {**NEW, "role": "PLATFORM_ADMIN", "is_active": False})
    assert User.objects.get().role == "STUDENT"


def test_registration_can_be_closed(client_for):
    PlatformSettings.load()
    PlatformSettings.objects.update(registration_open=False)
    assert client_for().post("/auth/register/", NEW).status_code == 403


def test_login_logout(client_for, student):
    user, client = student("Asha"), client_for()
    assert client.get("/auth/me/").status_code == 401
    bad = client.post("/auth/login/", {"email": user.email, "password": "wrong"})
    unknown = client.post("/auth/login/", {"email": "nobody@example.com", "password": "wrong"})
    assert bad.status_code == unknown.status_code == 400 and bad.data == unknown.data
    assert client.post("/auth/login/", {"email": user.email.upper(), "password": PASSWORD}).status_code == 200
    assert client.post("/auth/logout/").status_code == 204
    assert client.get("/auth/me/").status_code == 401


def test_login_requires_csrf(student):
    from rest_framework.test import APIClient

    client = APIClient(enforce_csrf_checks=True)
    response = client.post("/api/v1/auth/login/", {"email": "a@example.com", "password": "x"}, format="json")
    assert response.status_code == 403 and response.json()["error"]["code"] == "csrf_failed"


def test_logged_in_writes_require_csrf(student):
    from rest_framework.test import APIClient

    client = APIClient(enforce_csrf_checks=True)
    client.force_login(student("Asha"))
    assert client.patch("/api/v1/profile/", {"bio": "x"}, format="json").status_code == 403


def test_suspended_user_loses_access_at_once(client_for, student):
    user = student("Asha")
    client = client_for(user)
    User.objects.filter(pk=user.pk).update(is_active=False, suspended_reason="Spam")
    assert client.get("/auth/me/").status_code == 401
    response = client_for().post("/auth/login/", {"email": user.email, "password": PASSWORD})
    assert response.status_code == 403 and "Spam" in response.data["error"]["message"]
    # Someone who does not know the password learns nothing.
    response = client_for().post("/auth/login/", {"email": user.email, "password": "wrong"})
    assert response.data["error"]["code"] == "invalid_credentials"


def test_password_reset_works_once_and_hides_unknown_emails(client_for, student, commit):
    user, client = student("Asha"), client_for()
    with commit():
        assert client.post("/auth/password/forgot/", {"email": "nobody@example.com"}).status_code == 204
        assert client.post("/auth/password/forgot/", {"email": user.email}).status_code == 204
    assert len(mail.outbox) == 1
    body = {
        "uid": link_token(mail.outbox[0], "uid"),
        "token": link_token(mail.outbox[0]),
        "password": "another-good-secret",
    }
    assert client.post("/auth/password/reset/", {**body, "password": "short"}).status_code == 400
    assert client.post("/auth/password/reset/", body).status_code == 204
    assert client.post("/auth/password/reset/", body).status_code == 400
    assert (
        client.post("/auth/login/", {"email": user.email, "password": "another-good-secret"}).status_code
        == 200
    )


def test_change_password_ends_other_sessions(client_for, student):
    user = student("Asha")
    here, elsewhere = client_for(user), client_for(user)
    body = {"current_password": "wrong", "new_password": "another-good-secret"}
    assert here.post("/auth/password/change/", body).status_code == 400
    assert here.post("/auth/password/change/", {**body, "current_password": PASSWORD}).status_code == 204
    assert here.get("/auth/me/").status_code == 200
    assert elsewhere.get("/auth/me/").status_code == 401


def test_block_and_unblock(client_for, student):
    me, other = student("Asha"), student("Bala")
    client = client_for(me)
    assert client.post("/auth/blocks/", {"user_id": other.pk}).status_code == 204
    assert client.post("/auth/blocks/", {"user_id": me.pk}).status_code == 400
    assert [p["id"] for p in client.get("/auth/blocks/").data] == [str(other.pk)]
    assert client.get(f"/students/{other.profile.handle}/").status_code == 404
    assert client_for(other).get(f"/students/{me.profile.handle}/").status_code == 404
    client.delete(f"/auth/blocks/{other.pk}/")
    assert not Block.objects.exists()


def test_delete_account_anonymises_and_keeps_shared_history(client_for, student, past_session, project):
    me, other = student("Asha", offers={"Python": 3}), student("Bala")
    session = past_session(me, other, status="COMPLETED")
    item = project(me, members=[other])
    client = client_for(me)
    assert client.post("/auth/account/delete/", {"password": "wrong"}).status_code == 400
    assert client.post("/auth/account/delete/", {"password": PASSWORD}).status_code == 204
    me.refresh_from_db()
    item.refresh_from_db()
    assert me.full_name == "Former member" and "example.com" not in me.email and not me.is_active
    assert item.lead == other
    rows = client_for(other).get("/sessions/?tab=completed").data["results"]
    assert rows[0]["id"] == str(session.pk) and rows[0]["organizer"]["handle"] is None
    assert client_for(other).get("/reviews/pending/").data == []


def test_health(client_for, db):
    assert client_for().get("/api/health/").data["status"] == "ok"


def test_rate_limits_follow_the_account_not_the_shared_address(client_for, student, monkeypatch, mailoutbox):
    from django.core.cache import cache

    from apps.core.throttles import EmailThrottle, LoginThrottle, NetworkThrottle

    cache.clear()
    for throttle, rate in ((LoginThrottle, "3/min"), (EmailThrottle, "2/hour"), (NetworkThrottle, "12/min")):
        monkeypatch.setattr(throttle, "rate", rate, raising=False)
    asha, bala = student("Asha"), student("Bala")
    client = client_for()

    def log_in(email, password):
        return client.post("/auth/login/", {"email": email, "password": password}).status_code

    assert [log_in(asha.email, "wrong") for _ in range(4)] == [400, 400, 400, 429]
    assert log_in(asha.email.upper(), "wrong") == 429
    assert log_in(bala.email, PASSWORD) == 200

    visitor = client_for()
    forgot = [visitor.post("/auth/password/forgot/", {"email": asha.email}).status_code for _ in range(3)]
    assert forgot == [204, 204, 429]
    # Many different accounts from one address still reach the network limit.
    codes = [
        visitor.post("/auth/login/", {"email": f"p{n}@x.com", "password": "x"}).status_code for n in range(12)
    ]
    assert codes[0] == 400 and codes[-1] == 429
