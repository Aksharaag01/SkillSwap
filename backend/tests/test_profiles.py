from io import BytesIO

import pytest
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from apps.institutions.models import Institution, InstitutionAdmin
from apps.profiles.models import VerificationRequest
from tests.test_accounts import link_token

pytestmark = pytest.mark.django_db


def picture(name="me.png", size=(900, 600), kind="PNG"):
    out = BytesIO()
    Image.new("RGB", size, "navy").save(out, kind)
    return SimpleUploadedFile(name, out.getvalue())


def test_update_profile(client_for, student):
    client = client_for(student("Asha"))
    response = client.patch(
        "/profile/",
        {
            "bio": "I like databases and long train journeys.",
            "goals": ["LEARN", "BUILD", "LEARN"],
            "github_url": "https://github.com/asha",
            "full_name": "Asha R",
        },
    )
    assert response.status_code == 200
    assert response.data["goals"] == ["BUILD", "LEARN"] and response.data["full_name"] == "Asha R"
    assert {s["key"]: s["done"] for s in response.data["completion"]["steps"]}["bio"]


@pytest.mark.parametrize(
    "body",
    [
        {"github_url": "https://evil.com/github.com"},
        {"github_url": "javascript:alert(1)"},
        {"linkedin_url": "https://linkedin.com.evil.com/in/a"},
        {"goals": ["FAME"]},
        {"academic_year": 9},
        {"website_url": "ftp://example.com"},
    ],
)
def test_profile_validation(client_for, student, body):
    assert client_for(student("Asha")).patch("/profile/", body).status_code == 400


def test_private_fields_cannot_be_written(client_for, student):
    user = student("Asha")
    client_for(user).patch(
        "/profile/", {"reputation_score": 99, "college_verified_at": "2026-01-01T00:00:00Z", "handle": "root"}
    )
    user.profile.refresh_from_db()
    assert user.profile.reputation_score == 0 and not user.profile.college_verified_at
    assert user.profile.handle != "root"


def test_onboarding_needs_college_and_a_skill(client_for, student, skill):
    client = client_for(student("Asha", onboarded=False, institution=None))
    assert client.post("/profile/complete-onboarding/").status_code == 400
    college = Institution.objects.first()
    client.patch("/profile/", {"institution_id": str(college.pk)})
    assert client.post("/profile/complete-onboarding/").status_code == 400
    client.post(
        "/profile/skills/", {"skill_id": str(skill("Python").pk), "kind": "OFFERED", "proficiency": 2}
    )
    assert client.post("/profile/complete-onboarding/").status_code == 204
    assert client.get("/auth/me/").data["onboarded"]


def test_unverified_students_cannot_reach_others(client_for, student):
    other = student("Bala")
    client = client_for(student("Asha", verified=False))
    assert client.get("/profile/").status_code == 200
    for path in ("/students/", "/matches/learning/", "/projects/", "/conversations/"):
        response = client.get(path)
        assert response.status_code == 403 and "email" in response.data["error"]["message"]
    assert client.post("/requests/", {"recipient_id": str(other.pk), "kind": "TEAM_UP"}).status_code == 403


def test_availability(client_for, student):
    client = client_for(student("Asha"))
    good = {"weekday": 0, "start_time": "18:00", "end_time": "20:00"}
    assert client.put("/profile/availability/", {"slots": [good]}).status_code == 200
    for bad in (
        [{**good, "end_time": "17:00"}],
        [good, {**good, "start_time": "19:00", "end_time": "21:00"}],
        [{**good, "weekday": 7}],
    ):
        assert client.put("/profile/availability/", {"slots": bad}).status_code == 400
    assert len(client.get("/profile/").data["availability"]) == 1


def test_avatar_is_checked_and_reencoded(client_for, student):
    user = student("Asha")
    client = client_for(user)
    fake = SimpleUploadedFile("me.png", b"<script>alert(1)</script>", content_type="image/png")
    assert client.post("/profile/avatar/", {"avatar": fake}, format="multipart").status_code == 400
    assert client.post("/profile/avatar/", {"avatar": picture()}, format="multipart").status_code == 200
    user.profile.refresh_from_db()
    image = Image.open(user.profile.avatar.path)
    assert image.format == "WEBP" and image.size == (512, 512)
    assert client.delete("/profile/avatar/").status_code == 204


def test_avatar_size_limit(client_for, student, settings):
    settings.MAX_AVATAR_BYTES = 100
    response = client_for(student("Asha")).post("/profile/avatar/", {"avatar": picture()}, format="multipart")
    assert response.status_code == 400


def test_college_email_verification(client_for, student, commit):
    user = student("Asha")
    client = client_for(user)
    assert client.post("/profile/college-email/", {"email": "asha@gmail.com"}).status_code == 400
    with commit():
        assert client.post("/profile/college-email/", {"email": "asha@test.ac.in"}).status_code == 204
    token = link_token(mail.outbox[0])
    assert client_for().post("/profile/college-email/confirm/", {"token": token}).status_code == 204
    user.profile.refresh_from_db()
    assert user.profile.college_verified_at
    # The same address cannot verify a second account.
    second = client_for(student("Bala"))
    assert second.post("/profile/college-email/", {"email": "asha@test.ac.in"}).status_code == 400


def test_changing_college_removes_verification(client_for, student):
    from django.utils import timezone

    user = student("Asha", college_verified_at=timezone.now())
    other = Institution.objects.create(name="Other", city="Delhi", state="DL")
    client_for(user).patch("/profile/", {"institution_id": str(other.pk)})
    user.profile.refresh_from_db()
    assert user.profile.college_verified_at is None


def test_document_review(client_for, student, admin):
    user = student("Asha")
    client, staff = client_for(user), client_for(admin)
    bad = SimpleUploadedFile("id.pdf", b"MZ not a pdf")
    assert client.post("/profile/verification/", {"document": bad}, format="multipart").status_code == 400
    assert (
        client.post("/profile/verification/", {"document": picture()}, format="multipart").status_code == 201
    )
    assert (
        client.post("/profile/verification/", {"document": picture()}, format="multipart").status_code == 409
    )

    item = staff.get("/admin/verifications/").data["results"][0]
    path = f"/admin/verifications/{item['id']}/"
    assert client.get(path + "document/").status_code == 403
    document = staff.get(path + "document/")
    assert document.status_code == 200 and "sandbox" in document["Content-Security-Policy"]
    assert staff.post(path + "decide/", {"approve": False}).status_code == 400  # A reason is required.
    assert staff.post(path + "decide/", {"approve": True}).status_code == 200
    assert staff.post(path + "decide/", {"approve": True}).status_code == 409
    user.profile.refresh_from_db()
    assert user.profile.college_verified_at


def test_college_admin_sees_only_their_campus(client_for, student, admin):
    other = Institution.objects.create(name="Other", city="Delhi", state="DL")
    admin.role = "COLLEGE_ADMIN"
    admin.save()
    InstitutionAdmin.objects.create(user=admin, institution=other)
    client_for(student("Asha")).post("/profile/verification/", {"document": picture()}, format="multipart")
    mine = student("Bala", institution=other)
    client_for(mine).post("/profile/verification/", {"document": picture()}, format="multipart")
    staff = client_for(admin)
    assert [v["person"]["id"] for v in staff.get("/admin/verifications/").data["results"]] == [str(mine.pk)]
    foreign = VerificationRequest.objects.exclude(institution=other).get()
    assert staff.post(f"/admin/verifications/{foreign.pk}/decide/", {"approve": True}).status_code == 404
    assert staff.get("/admin/dashboard/").status_code == 403
