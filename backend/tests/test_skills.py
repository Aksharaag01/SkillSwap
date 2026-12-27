from datetime import timedelta

import pytest
from django.utils import timezone

from apps.skills.models import AssessmentAttempt, AssessmentQuestion, StudentSkill

pytestmark = pytest.mark.django_db


def test_add_update_remove(client_for, student, skill):
    client = client_for(student("Asha"))
    body = {
        "skill_id": str(skill("Python").pk),
        "kind": "OFFERED",
        "proficiency": 3,
        "description": "Two years",
    }
    created = client.post("/profile/skills/", body)
    assert created.status_code == 201 and created.data["labels"] == ["SELF_REPORTED"]
    duplicate = client.post("/profile/skills/", body)
    assert duplicate.status_code == 400 and "skill_id" in duplicate.data["error"]["fields"]
    assert client.post("/profile/skills/", {**body, "kind": "WANTED"}).status_code == 201
    path = f"/profile/skills/{created.data['id']}/"
    assert client.patch(path, {"proficiency": 4}).data["proficiency"] == 4
    assert client.patch(path, {"proficiency": 5}).status_code == 400
    assert client.delete(path).status_code == 204
    assert len(client.get("/profile/skills/").data) == 1


def test_cannot_touch_another_students_skill(client_for, student):
    owner = student("Asha", offers={"Python": 3})
    path = f"/profile/skills/{StudentSkill.objects.get(student=owner.profile).pk}/"
    client = client_for(student("Bala"))
    assert client.patch(path, {"proficiency": 1}).status_code == 404
    assert client.delete(path).status_code == 404


def test_directory_search(client_for, skill):
    skill("Python")
    skill("React")
    assert [s["name"] for s in client_for().get("/skills/?q=pyt").data["results"]] == ["Python"]


@pytest.fixture
def quiz(skill):
    for n in range(6):
        AssessmentQuestion.objects.create(
            skill=skill("Python"), prompt=f"Q{n}", options=["right", "wrong"], correct_option=0
        )
    return f"/assessments/{skill('Python').pk}/"


def test_passing_an_assessment_earns_the_label(client_for, student, quiz):
    user = student("Asha", offers={"Python": 3})
    client = client_for(user)
    started = client.post(quiz)
    assert started.status_code == 200 and len(started.data["questions"]) == 5
    assert "correct_option" not in started.data["questions"][0]
    # Reloading keeps the same questions.
    assert client.post(quiz).data["questions"] == started.data["questions"]
    answers = {q["id"]: 0 for q in started.data["questions"]}
    result = client.put(quiz, {"answers": answers})
    assert result.data == {"score": 100, "passed": True, "pass_percent": 80}
    assert client.get("/profile/skills/").data[0]["labels"] == ["ASSESSMENT_VERIFIED"]
    user.profile.refresh_from_db()
    assert user.profile.reputation_score > 0
    assert client.post(quiz).status_code == 409


def test_failing_requires_a_wait(client_for, student, quiz):
    client = client_for(student("Asha", offers={"Python": 3}))
    client.post(quiz)
    assert client.put(quiz, {"answers": {}}).data["passed"] is False
    assert client.post(quiz).data["error"]["code"] == "retry_later"
    AssessmentAttempt.objects.update(created_at=timezone.now() - timedelta(hours=25))
    assert client.post(quiz).status_code == 200


def test_assessment_rules(client_for, student, quiz):
    assert client_for(student("Asha")).post(quiz).data["error"]["code"] == "skill_not_offered"
    client = client_for(student("Bala", offers={"Python": 2}))
    started = client.post(quiz)
    AssessmentAttempt.objects.update(expires_at=timezone.now() - timedelta(minutes=1))
    answers = {q["id"]: 0 for q in started.data["questions"]}
    assert client.put(quiz, {"answers": answers}).data["error"]["code"] == "attempt_expired"
