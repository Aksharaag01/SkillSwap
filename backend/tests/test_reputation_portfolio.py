from datetime import timedelta

import pytest
from django.utils import timezone

from apps.collaboration.models import LearningSession
from apps.reputation.models import Review
from apps.reputation.services import breakdown

pytestmark = pytest.mark.django_db
RATINGS = {"reliability": 5, "communication": 5, "skill_quality": 5}


def points(user):
    return {c["key"]: c["points"] for c in breakdown(user)["components"]}


def review(client, to, **context):
    return client.post("/reviews/", {"reviewee_id": str(to.pk), **RATINGS, **context})


@pytest.fixture
def pair(student):
    return student("Asha"), student("Bala", offers={"Python": 3, "React": 2})


def test_review_after_completed_session(client_for, pair, past_session, skill):
    asha, bala = pair
    session = past_session(asha, bala, status="COMPLETED")
    client = client_for(asha)
    pending = client.get("/reviews/pending/").data
    assert pending[0]["person"]["full_name"] == "Bala" and pending[0]["skills"][0]["name"] == "Python"
    wrong = review(client, bala, session_id=str(session.pk), endorsed_skill_ids=[str(skill("React").pk)])
    assert wrong.status_code == 400 and not Review.objects.exists()  # React was not part of the session.
    good = review(client, bala, session_id=str(session.pk), endorsed_skill_ids=[str(skill("Python").pk)])
    assert good.status_code == 201
    assert review(client, bala, session_id=str(session.pk)).data["error"]["code"] == "already_reviewed"
    assert client.get("/reviews/pending/").data == []
    labels = {s["skill"]["name"]: s["labels"] for s in client_for(bala).get("/profile/skills/").data}
    assert labels == {"Python": ["PEER_ENDORSED"], "React": ["SELF_REPORTED"]}


def test_fake_reviews_are_refused(client_for, pair, past_session, student, project):
    asha, bala = pair
    outsider = student("Outsider")
    done, open_ = past_session(asha, bala, status="COMPLETED"), past_session(asha, bala)
    assert review(client_for(outsider), bala, session_id=str(done.pk)).status_code == 403
    assert review(client_for(asha), outsider, session_id=str(done.pk)).status_code == 403
    assert review(client_for(asha), asha, session_id=str(done.pk)).status_code == 403
    assert review(client_for(asha), bala, session_id=str(open_.pk)).data["error"]["code"] == "not_completed"
    assert review(client_for(asha), bala).status_code == 400
    item = project(asha, members=[bala])
    assert review(client_for(asha), bala, project_id=str(item.pk)).data["error"]["code"] == "not_completed"
    assert (
        client_for(asha)
        .post(
            "/reviews/",
            {"reviewee_id": str(bala.pk), "session_id": str(done.pk), **RATINGS, "reliability": 6},
        )
        .status_code
        == 400
    )


def test_learner_cannot_endorse_the_wrong_direction(client_for, pair, past_session, skill):
    asha, bala = pair
    session = past_session(bala, asha, status="COMPLETED", teacher="partner")  # Asha taught.
    response = review(
        client_for(asha), bala, session_id=str(session.pk), endorsed_skill_ids=[str(skill("Python").pk)]
    )
    assert response.status_code == 400


def test_repeating_with_one_friend_stops_adding_points(pair, past_session, student):
    asha, bala = pair
    for n in range(6):
        past_session(asha, bala, status="COMPLETED", ends_at=timezone.now() - timedelta(days=n + 1))
    assert points(asha)["sessions"] == 9  # Three of ten sessions, out of 30 points.
    past_session(asha, student("Carl"), status="COMPLETED")
    assert points(asha)["sessions"] == 12


def test_each_reviewer_counts_once(client_for, pair, past_session):
    asha, bala = pair
    for n in range(4):
        session = past_session(asha, bala, status="COMPLETED", ends_at=timezone.now() - timedelta(days=n + 1))
        assert review(client_for(asha), bala, session_id=str(session.pk)).status_code == 201
    assert points(bala)["feedback"] == 4  # One of five reviewers, out of 20 points.


def test_score_is_transparent_and_capped(pair):
    data = breakdown(pair[0])
    assert data["score"] == 0 and sum(c["max_points"] for c in data["components"]) == 100
    assert all(c["explanation"] for c in data["components"])


def test_solo_projects_do_not_count(pair, project, client_for):
    asha, bala = pair
    solo, team = project(asha, title="Solo"), project(asha, members=[bala], title="Team")
    for item in (solo, team):
        client_for(asha).post(f"/projects/{item.pk}/milestones/", {"title": "Done", "status": "DONE"})
        client_for(asha).post(f"/projects/{item.pk}/status/", {"status": "COMPLETED"})
    assert points(asha)["projects"] == 6.2


# --- Portfolio -------------------------------------------------------------
@pytest.mark.parametrize(
    "visibility, anonymous, member", [("PUBLIC", 200, 200), ("STUDENTS", 404, 200), ("PRIVATE", 404, 404)]
)
def test_visibility(client_for, pair, visibility, anonymous, member):
    asha, bala = pair
    owner = client_for(asha)
    assert owner.patch("/portfolio/", {"visibility": visibility}).status_code == 200
    path = f"/portfolios/{asha.profile.handle}/"
    assert client_for().get(path).status_code == anonymous
    assert client_for(bala).get(path).status_code == member
    assert owner.get(path).data["is_owner"]


def test_portfolio_shows_only_recorded_proof(client_for, pair, past_session, project):
    asha, bala = pair
    past_session(asha, bala, status="COMPLETED")
    unfinished = project(asha, members=[bala], title="Unfinished")
    client_for(bala).post(f"/projects/{unfinished.pk}/contributions/", {"title": "Unconfirmed work"})
    data = client_for(asha).get(f"/portfolios/{bala.profile.handle}/").data
    assert data["projects"] == [] and data["contributions"] == []
    assert data["session_count"] == 1 and data["sessions"][0]["taught"]
    assert "Asha" not in str(data["sessions"])
    client_for(bala).patch("/portfolio/", {"show_sessions": False, "show_reputation": False})
    data = client_for(asha).get(f"/portfolios/{bala.profile.handle}/").data
    assert data["sessions"] == [] and data["session_count"] is None and data["reputation"] is None


def test_repositories(client_for, pair):
    asha, bala = pair
    client = client_for(asha)
    body = {"name": "form-kit", "url": "https://github.com/asha/form-kit"}
    created = client.post("/portfolio/repositories/", body)
    assert created.status_code == 201
    assert client.post("/portfolio/repositories/", body).status_code == 400
    assert (
        client.post("/portfolio/repositories/", {**body, "url": "https://gitlab.com/a/b"}).status_code == 400
    )
    path = f"/portfolio/repositories/{created.data['id']}/"
    assert client_for(bala).delete(path).status_code == 404
    assert client.delete(path).status_code == 204


def test_achievement_verification(client_for, pair, admin):
    asha, bala = pair
    client, staff = client_for(asha), client_for(admin)
    body = {"title": "Hackathon winner", "issuer": "Club", "achieved_on": "2025-01-05"}
    created = client.post("/portfolio/achievements/", {**body, "status": "VERIFIED"}).data
    assert created["status"] == "SELF_REPORTED"
    path = f"/portfolio/achievements/{created['id']}/"
    assert client.post(path + "request-review/").status_code == 400  # Needs proof.
    client.patch(path, {"proof_url": "https://example.com/results"})
    assert client.post(path + "request-review/").data["status"] == "PENDING"
    seen = client_for(bala).get(f"/portfolios/{asha.profile.handle}/").data["achievements"][0]
    assert seen["status"] == "SELF_REPORTED"
    assert client.post(f"/admin/achievements/{created['id']}/decide/", {"approve": True}).status_code == 403
    assert staff.post(f"/admin/achievements/{created['id']}/decide/", {"approve": True}).status_code == 200
    assert points(asha)["verified"] == 2.5
    assert client.patch(path, {"title": "World champion"}).data["status"] == "SELF_REPORTED"
    assert points(asha)["verified"] == 0


def test_completed_sessions_cannot_be_created_through_the_api(client_for, pair, connect, skill):
    asha, bala = pair
    connect(asha, bala)
    start = timezone.now() + timedelta(days=1)
    response = client_for(asha).post(
        "/sessions/",
        {
            "partner_id": str(bala.pk),
            "skill_id": str(skill("Python").pk),
            "topic": "x",
            "status": "COMPLETED",
            "starts_at": start.isoformat(),
            "ends_at": (start + timedelta(hours=1)).isoformat(),
        },
    )
    assert response.status_code == 201 and LearningSession.objects.get().status == "PROPOSED"
