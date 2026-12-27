import pytest
from django.test.utils import CaptureQueriesContext

from apps.accounts.services import block_user
from apps.institutions.models import Department, Institution
from apps.matching import services
from apps.matching.models import Match
from apps.opportunities.models import Company, Opportunity

pytestmark = pytest.mark.django_db


def names(response):
    return [row["user"]["full_name"] for row in response.data["results"]]


@pytest.fixture
def asha(student):
    return student("Asha", offers={"Python": 3}, wants={"React": 2})


def test_ranked_reciprocal_first_with_explanations(client_for, asha, student):
    student("Weak", offers={"React": 1})
    student("Strong", offers={"React": 4}, wants={"Python": 2})
    student("Unrelated", offers={"Java": 4})
    response = client_for(asha).get("/matches/learning/")
    assert names(response) == ["Strong", "Weak"]
    match = response.data["results"][0]["match"]
    assert match["is_reciprocal"] and 0 < match["total"] <= 100
    assert match["reasons"][0] == {"component": "skill", "text": "Can teach you React (expert)"}
    assert names(client_for(asha).get("/matches/learning/?reciprocal=true")) == ["Strong"]


def test_no_duplicates_after_many_refreshes(asha, student):
    other = student("Bala", offers={"React": 3}, wants={"Python": 2})
    for _ in range(3):
        services.refresh(asha.profile.pk)
        services.refresh(other.profile.pk)
    assert Match.objects.count() == 2  # One row in each direction.


def test_exclusions(client_for, asha, student):
    student("Hidden", offers={"React": 3}, is_discoverable=False)
    student("Unverified", offers={"React": 3}, verified=False)
    student("Newcomer", offers={"React": 3}, onboarded=False)
    blocked, blocker = student("Blocked", offers={"React": 3}), student("Blocker", offers={"React": 3})
    suspended = student("Suspended", offers={"React": 3})
    suspended.is_active = False
    suspended.save()
    block_user(asha, blocked)
    block_user(blocker, asha)
    client = client_for(asha)
    assert names(client.get("/matches/learning/")) == []
    assert names(client.get("/students/")) == []


def test_block_after_matching_removes_the_match_both_ways(client_for, asha, student):
    other = student("Bala", offers={"React": 3}, wants={"Python": 2})
    assert names(client_for(asha).get("/matches/learning/")) == ["Bala"]
    client_for(asha).post("/auth/blocks/", {"user_id": str(other.pk)})
    assert names(client_for(asha).get("/matches/learning/")) == []
    assert names(client_for(other).get("/matches/learning/")) == []


def test_list_updates_when_skills_change(client_for, asha, student, commit):
    other = student("Bala", offers={"React": 3})
    client = client_for(asha)
    assert names(client.get("/matches/learning/")) == ["Bala"]
    theirs = client_for(other)
    skill_id = theirs.get("/profile/skills/").data[0]["id"]
    with commit():
        theirs.delete(f"/profile/skills/{skill_id}/")
    # The change was made by the other student, so this checks the reverse update.
    assert names(client.get("/matches/learning/")) == []


def test_filters(client_for, asha, student, skill):
    college = Institution.objects.create(name="Second", city="Delhi", state="DL")
    branch = Department.objects.create(name="Design")
    student("Bala", offers={"React": 2, "Figma": 4})
    student("Chitra", offers={"React": 4}, institution=college, department=branch)
    client = client_for(asha)
    for path in ("/matches/learning/", "/students/"):
        assert names(client.get(f"{path}?college={college.pk}")) == ["Chitra"]
        assert names(client.get(f"{path}?department={branch.pk}")) == ["Chitra"]
        assert names(client.get(f"{path}?skill={skill('React').pk}&level=3")) == ["Chitra"]
        assert names(client.get(f"{path}?skill={skill('Figma').pk}")) == ["Bala"]
        assert names(client.get(f"{path}?q=bala")) == ["Bala"]
        assert client.get(f"{path}?skill=not-an-id").status_code == 400


def test_pagination(client_for, asha, student):
    for n in range(5):
        student(f"Person {n}", offers={"React": 3})
    client = client_for(asha)
    first = client.get("/matches/learning/?page_size=2")
    pages = [names(client.get(f"/matches/learning/?page_size=2&page={p}")) for p in (1, 2, 3)]
    assert first.data["count"] == 5 and first.data["total_pages"] == 3
    assert len({n for page in pages for n in page}) == 5


def test_query_count_does_not_grow(client_for, asha, student):
    from django.db import connection

    client = client_for(asha)

    def measure(path):
        client.get(path)
        with CaptureQueriesContext(
            connection,
        ) as queries:
            assert client.get(path).status_code == 200
        return len(queries)

    paths = ("/matches/learning/", "/students/", "/students/sections/")
    student("P0", offers={"React": 3, "Java": 2}, wants={"Python": 1}, goals=["BUILD"])
    before = [measure(p) for p in paths]
    for n in range(1, 6):
        student(f"P{n}", offers={"React": 3, "Java": 2}, wants={"Python": 1})
    services.refresh(asha.profile.pk)
    assert [measure(p) for p in paths] == before


def test_cards_never_expose_private_data(client_for, asha, student):
    other = student("Bala", offers={"React": 3}, college_email="bala@test.ac.in")
    client = client_for(asha)
    for path in (
        "/students/",
        "/students/sections/",
        "/matches/learning/",
        f"/students/{other.profile.handle}/",
        f"/portfolios/{other.profile.handle}/",
    ):
        body = client.get(path).content.decode()
        assert "Bala" in body and other.email not in body and "bala@test.ac.in" not in body


def test_sections(client_for, asha, student):
    student("Expert", offers={"React": 4}, wants={"Python": 1})
    student("Builder", offers={"Java": 2}, goals=["BUILD"])
    data = client_for(asha).get("/students/sections/").data
    people = {key: [r["user"]["full_name"] for r in rows] for key, rows in data.items()}
    assert people["recommended"] == people["partners"] == people["experts"] == ["Expert"]
    assert people["teammates"] == ["Builder"]


def test_team_suggestions_target_missing_skills(client_for, asha, student, project):
    item = project(asha, needs={"Python": 2, "React": 3, "Figma": 2})
    best = student("Best", offers={"React": 3, "Figma": 3}, goals=["BUILD"])
    student("Partial", offers={"Figma": 1})
    student("Redundant", offers={"Python": 4})  # The lead already covers Python.
    client = client_for(asha)
    rows = client.get(f"/projects/{item.pk}/suggestions/").data
    assert [r["user"]["full_name"] for r in rows] == ["Best", "Partial"]
    assert rows[0]["match"]["reasons"][0]["text"].startswith("Brings")
    client.post(f"/projects/{item.pk}/invite/", {"user_id": str(best.pk)})
    assert [r["user"]["full_name"] for r in client.get(f"/projects/{item.pk}/suggestions/").data] == [
        "Partial"
    ]
    assert client_for(best).get(f"/projects/{item.pk}/suggestions/").status_code == 403


def test_opportunity_matches(client_for, asha, student, project, skill):
    from datetime import date, timedelta

    lead = student("Lead")
    project(lead, needs={"Python": 2}, title="Needs Asha")
    project(lead, needs={"Java": 2}, title="Not relevant")
    project(asha, needs={"Python": 2}, title="My own")
    company = Company.objects.create(name="Acme")
    for title, days in (("Open", 10), ("Closed", -1)):
        item = Opportunity.objects.create(
            company=company,
            title=title,
            description="x",
            kind="INTERNSHIP",
            apply_url="https://example.com",
            closes_on=date.today() + timedelta(days=days),
        )
        item.skills.add(skill("Python"))
    rows = client_for(asha).get("/matches/opportunities/").data["results"]
    titles = {(r["project"] or r["opportunity"])["title"] for r in rows}
    assert titles == {"Needs Asha", "Open"}
    totals = [r["match"]["total"] for r in rows]
    assert totals == sorted(totals, reverse=True)


def test_connected_students_stay_visible_after_hiding(client_for, asha, student, connect):
    friend, stranger = student("Friend", is_discoverable=False), student("Stranger", is_discoverable=False)
    connect(asha, friend)
    client = client_for(asha)
    assert client.get(f"/students/{friend.profile.handle}/").data["relationship"]["status"] == "CONNECTED"
    assert client.get(f"/students/{stranger.profile.handle}/").status_code == 404
