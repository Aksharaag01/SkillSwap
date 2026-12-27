from datetime import date, timedelta

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from apps.accounts.services import block_user
from apps.notifications.models import Notification
from apps.projects.models import Project

pytestmark = pytest.mark.django_db


@pytest.fixture
def team(student, project):
    lead, member = student("Lead", offers={"Python": 3}), student("Member", offers={"React": 3})
    return lead, member, project(lead, members=[member], needs={"Python": 2, "React": 2})


def test_create_edit_browse(client_for, student, skill):
    lead = student("Lead", offers={"Python": 3})
    client = client_for(lead)
    body = {
        "title": "Mess menu",
        "description": "Rate meals",
        "category": "WEB",
        "team_size": 3,
        "deadline": (date.today() + timedelta(days=30)).isoformat(),
        "skills": [
            {"skill_id": str(skill("Python").pk), "min_proficiency": 2},
            {"skill_id": str(skill("React").pk)},
        ],
    }
    created = client.post("/projects/", body)
    assert created.status_code == 201 and created.data["member_count"] == 1
    path = f"/projects/{created.data['id']}/"
    detail = client.get(path).data
    assert detail["is_lead"] and detail["missing_skill_ids"] == [str(skill("React").pk)]
    assert client.patch(path, {"title": "Mess menu 2"}).data["title"] == "Mess menu 2"
    assert client.patch(path, {"skills": []}).status_code == 400

    other = client_for(student("Other"))
    for query, count in (
        (f"skill={skill('React').pk}", 1),
        (f"skill={skill('Java').pk}", 0),
        ("q=mess", 1),
        ("category=DATA", 0),
        ("status=RECRUITING", 1),
        ("mine=true", 0),
    ):
        assert other.get(f"/projects/?{query}").data["count"] == count, query
    assert other.patch(path, {"title": "Mine now"}).status_code == 403
    assert other.delete(path).status_code == 403
    assert client.delete(path).status_code == 204


@pytest.mark.parametrize(
    "change",
    [
        {"team_size": 1},
        {"team_size": 50},
        {"deadline": "2020-01-01"},
        {"category": "NOPE"},
        {"title": ""},
        {"skills": []},
        {"repository_url": "https://example.com/repo"},
        {"demo_url": "javascript:alert(1)"},
    ],
)
def test_create_validation(client_for, student, skill, change):
    body = {
        "title": "T",
        "description": "D",
        "category": "WEB",
        "team_size": 3,
        "skills": [{"skill_id": str(skill("Python").pk), "min_proficiency": 2}],
        **change,
    }
    assert client_for(student("Lead")).post("/projects/", body).status_code == 400


def test_join_request_flow(client_for, student, project):
    lead, applicant = student("Lead"), student("Applicant")
    item = project(lead, team_size=2)
    mine, theirs = client_for(applicant), client_for(lead)
    sent = mine.post(f"/projects/{item.pk}/join/", {"message": "I can help", "role": "Back end"})
    assert sent.status_code == 201
    assert mine.post(f"/projects/{item.pk}/join/").data["error"]["code"] == "duplicate_invitation"
    path = f"/project-invitations/{sent.data['id']}/"
    assert mine.post(path + "accept/").status_code == 403  # Cannot approve your own request.
    assert client_for(student("Outsider")).post(path + "accept/").status_code == 404
    assert theirs.get(f"/projects/{item.pk}/invitations/").data[0]["message"] == "I can help"
    assert theirs.post(path + "accept/").data["status"] == "ACCEPTED"
    assert item.members.get(user=applicant).role == "Back end"
    late = client_for(student("Late")).post(f"/projects/{item.pk}/join/")
    assert late.data["error"]["code"] == "team_full"


def test_invite_flow(client_for, student, project):
    lead, guest = student("Lead"), student("Guest")
    item = project(lead)
    sent = client_for(lead).post(f"/projects/{item.pk}/invite/", {"user_id": str(guest.pk), "role": "Design"})
    assert sent.status_code == 201
    path = f"/project-invitations/{sent.data['id']}/"
    assert client_for(lead).post(path + "accept/").status_code == 403
    assert client_for(guest).get("/project-invitations/").data["count"] == 1
    assert client_for(guest).post(path + "accept/").status_code == 200
    assert client_for(guest).post(path + "reject/").data["error"]["code"] == "not_pending"
    assert client_for(guest).get(f"/projects/{item.pk}/").data["is_member"]


def test_blocked_students_cannot_invite_or_find_each_other(client_for, student, project):
    lead, guest = student("Lead"), student("Guest")
    item = project(lead)
    block_user(guest, lead)
    assert (
        client_for(lead).post(f"/projects/{item.pk}/invite/", {"user_id": str(guest.pk)}).status_code == 404
    )
    assert client_for(guest).get(f"/projects/{item.pk}/").status_code == 404


def test_member_management(client_for, team):
    lead, member, item = team
    row = item.members.get(user=member)
    path = f"/projects/{item.pk}/members/{row.pk}/"
    assert client_for(member).patch(path, {"role": "Boss"}).status_code == 403
    assert client_for(lead).patch(path, {"role": "Front end"}).status_code == 200
    assert client_for(lead).post(f"/projects/{item.pk}/leave/").data["error"]["code"] == "lead_cannot_leave"
    assert client_for(lead).patch(path, {"make_lead": True}).data["is_lead"] is False
    assert client_for(lead).post(f"/projects/{item.pk}/leave/").status_code == 204
    own = item.members.get(user=member)
    assert client_for(member).delete(f"/projects/{item.pk}/members/{own.pk}/").status_code == 409


def test_workspace_is_for_members(client_for, team, student):
    _, _, item = team
    outsider = client_for(student("Outsider"))
    for path in ("milestones", "contributions"):
        assert outsider.get(f"/projects/{item.pk}/{path}/").status_code == 403
        assert outsider.post(f"/projects/{item.pk}/{path}/", {"title": "x"}).status_code == 403


def test_milestones_and_completion(client_for, team, student):
    lead, member, item = team
    path = f"/projects/{item.pk}/"
    created = client_for(member).post(path + "milestones/", {"title": "Launch", "assignee_id": str(lead.pk)})
    assert created.status_code == 201 and created.data["assignee"]["full_name"] == "Lead"
    outsider = student("Outsider")
    bad = client_for(lead).post(path + "milestones/", {"title": "x", "assignee_id": str(outsider.pk)})
    assert bad.status_code == 400
    assert (
        client_for(lead).post(path + "status/", {"status": "COMPLETED"}).data["error"]["code"]
        == "no_milestones"
    )
    one = f"{path}milestones/{created.data['id']}/"
    assert client_for(member).patch(one, {"status": "DONE"}).data["completed_at"]
    assert Notification.objects.filter(user=lead, kind="MILESTONE_UPDATE").count() == 2
    assert client_for(member).delete(one).status_code == 403
    assert client_for(member).post(path + "status/", {"status": "COMPLETED"}).status_code == 403
    assert client_for(lead).post(path + "status/", {"status": "COMPLETED"}).data["status"] == "COMPLETED"
    # A completed project is evidence, so it is final.
    assert client_for(lead).post(path + "status/", {"status": "RECRUITING"}).status_code == 409
    assert client_for(lead).delete(path).status_code == 409
    assert client_for(lead).patch(path, {"title": "Changed"}).status_code == 409
    assert client_for(lead).patch(path, {"demo_url": "https://example.com"}).status_code == 200


def test_contributions_need_a_teammate_and_give_evidence(client_for, team, skill):
    lead, member, item = team
    path = f"/projects/{item.pk}/"
    body = {"title": "Built the interface", "skill_ids": [str(skill("React").pk)]}
    created = client_for(member).post(path + "contributions/", body)
    one = f"{path}contributions/{created.data['id']}/"
    assert client_for(member).post(one + "confirm/").data["error"]["code"] == "own_contribution"
    assert client_for(lead).post(one + "confirm/").data["confirmed_by"]["full_name"] == "Lead"
    assert client_for(lead).post(one + "confirm/").status_code == 409
    assert client_for(member).delete(one).status_code == 409

    def labels():
        return client_for(member).get("/profile/skills/").data[0]["labels"]

    assert labels() == ["SELF_REPORTED"]  # The project is not finished yet.
    client_for(member).post(path + "milestones/", {"title": "Launch", "status": "DONE"})
    client_for(lead).post(path + "status/", {"status": "COMPLETED"})
    assert labels() == ["EVIDENCE_BACKED"]


def test_archived_and_hidden_projects_are_for_members_only(client_for, team, student):
    lead, member, item = team
    outsider = client_for(student("Outsider"))
    client_for(lead).post(f"/projects/{item.pk}/status/", {"status": "ARCHIVED"})
    assert outsider.get(f"/projects/{item.pk}/").status_code == 404
    assert client_for(member).get(f"/projects/{item.pk}/").status_code == 200
    assert client_for(lead).get("/projects/?mine=true").data["count"] == 1


def test_project_list_query_count(client_for, student, project):
    client = client_for(student("Viewer"))
    lead = student("Lead")

    def measure():
        with CaptureQueriesContext(connection) as queries:
            client.get("/projects/")
        return len(queries)

    project(lead)
    client.get("/projects/")
    before = measure()
    for n in range(5):
        project(lead, title=f"P{n}")
    assert measure() == before and Project.objects.count() == 6
