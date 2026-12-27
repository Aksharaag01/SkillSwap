from datetime import timedelta

import pytest
from django.urls import get_resolver
from django.utils import timezone

from apps.accounts.models import User
from apps.analytics.models import ActivityDay
from apps.core.dates import local_today
from apps.institutions.models import Institution
from apps.messaging.models import Message
from apps.messaging.services import get_or_create_direct
from apps.moderation.models import AuditLog, Report

pytestmark = pytest.mark.django_db


def admin_paths(patterns=None, prefix="/"):
    """Every /admin/ route, so a new one is covered without editing this test."""
    for item in patterns or get_resolver().url_patterns:
        path = prefix + str(item.pattern).replace("(?P<pk>[^/.]+)", "<uuid:pk>").replace("^", "").replace(
            "$", ""
        )
        if hasattr(item, "url_patterns"):
            yield from admin_paths(item.url_patterns, path)
        elif path.startswith("/api/v1/admin/"):
            path = path.replace("\\Z", "")
            yield path.replace("<uuid:pk>", "00000000-0000-0000-0000-000000000000")


def test_every_admin_route_refuses_students_and_visitors(client_for, student):
    paths = sorted(set(admin_paths()))
    assert len(paths) >= 20
    client, visitor = client_for(student("Asha")), client_for()
    for path in paths:
        for method in ("get", "post", "patch", "delete"):
            assert getattr(client, method)(path).status_code in (403, 405), (method, path)
            assert getattr(visitor, method)(path).status_code in (401, 405), (method, path)


def test_suspend_and_restore(client_for, student, admin):
    user, staff = student("Asha", offers={"React": 3}), client_for(admin)
    path = f"/admin/users/{user.pk}/"
    assert staff.patch(path, {"is_active": False}).status_code == 400  # A reason is required.
    assert staff.patch(path, {"is_active": False, "reason": "Spam"}).data["is_active"] is False
    assert staff.get("/admin/users/?status=suspended").data["count"] == 1
    assert staff.patch(path, {"is_active": True}).data["is_active"] is True
    assert staff.patch(f"/admin/users/{admin.pk}/", {"is_active": False, "reason": "x"}).status_code == 403
    assert [e.action for e in AuditLog.objects.all()] == ["user.restored", "user.suspended"]
    assert staff.get("/admin/audit-log/").data["results"][0]["actor"] == "Admin"


def test_user_search(client_for, student, admin):
    student("Asha")
    student("Bala", verified=False)
    staff = client_for(admin)
    assert staff.get("/admin/users/?q=ash").data["count"] == 1
    assert staff.get("/admin/users/?status=unverified").data["results"][0]["full_name"] == "Bala"
    assert staff.get("/admin/users/?role=PLATFORM_ADMIN").data["count"] == 1


def report(client, kind, pk):
    return client.post("/reports/", {"target_type": kind, "target_id": str(pk), "reason": "SPAM"})


def test_reports_can_hide_content(client_for, student, admin, connect, project):
    asha, bala = student("Asha"), student("Bala")
    connect(asha, bala)
    chat = get_or_create_direct(asha, bala)
    message = Message.objects.create(conversation=chat, sender=bala, body="Buy now")
    item = project(bala)
    client, staff = client_for(asha), client_for(admin)
    assert report(client, "MESSAGE", message.pk).status_code == 201
    assert report(client, "MESSAGE", message.pk).data["error"]["code"] == "already_reported"
    assert report(client, "PROJECT", item.pk).status_code == 201
    assert report(client, "USER", asha.pk).status_code == 400
    assert report(client_for(student("Outsider")), "MESSAGE", message.pk).status_code == 404

    for row in staff.get("/admin/reports/").data["results"]:
        path = f"/admin/reports/{row['id']}/resolve/"
        assert row["snapshot"]
        assert staff.post(path, {"action": "HIDE_CONTENT"}).status_code == 400
        assert staff.post(path, {"action": "HIDE_CONTENT", "note": "Spam"}).status_code == 200
        assert staff.post(path, {"action": "DISMISS"}).status_code == 409
    shown = client.get(f"/conversations/{chat.pk}/messages/").data["results"][0]
    assert shown["is_removed"] and shown["body"] == ""
    assert client.get(f"/projects/{item.pk}/").status_code == 404


def test_report_can_suspend(client_for, student, admin):
    asha, bala = student("Asha"), student("Bala")
    report(client_for(asha), "USER", bala.pk)
    pk = Report.objects.get().pk
    client_for(admin).post(f"/admin/reports/{pk}/resolve/", {"action": "SUSPEND", "note": "Harassment"})
    assert User.objects.get(pk=bala.pk).is_active is False


def test_directory(client_for, student, admin, skill):
    from apps.skills.models import SkillCategory

    student("Asha", offers={"Python": 3})
    staff = client_for(admin)
    college = staff.post(
        "/admin/institutions/",
        {"name": "New College", "city": "Pune", "state": "MH", "domains": ["new.ac.in", "alumni.new.ac.in"]},
    )
    assert college.status_code == 201 and college.data["domains"] == ["alumni.new.ac.in", "new.ac.in"]
    path = f"/admin/institutions/{college.data['id']}/"
    assert staff.patch(path, {"domains": ["new.ac.in"]}).data["domains"] == ["new.ac.in"]
    assert (
        staff.post(
            "/admin/institutions/", {"name": "Copy", "city": "Pune", "state": "MH", "domains": ["new.ac.in"]}
        ).status_code
        == 400
    )
    assert staff.delete(path).status_code == 204
    in_use = Institution.objects.get(name="Test College")
    assert staff.delete(f"/admin/institutions/{in_use.pk}/").data["error"]["code"] == "in_use"

    category = str(SkillCategory.objects.get().pk)
    assert staff.post("/admin/skills/", {"name": "PYTHON", "category_id": category}).status_code == 400
    assert staff.post("/admin/skills/", {"name": "Rust", "category_id": category}).status_code == 201
    company = staff.post("/admin/companies/", {"name": "Acme"}).data["id"]
    opportunity = {
        "company_id": company,
        "title": "Intern",
        "description": "x",
        "kind": "INTERNSHIP",
        "apply_url": "https://example.com",
        "closes_on": "2099-01-01",
        "skill_ids": [str(skill("Python").pk)],
    }
    assert staff.post("/admin/opportunities/", opportunity).status_code == 201
    assert client_for(student("Bala")).get("/opportunities/?kind=INTERNSHIP").data["count"] == 1


def test_failed_delete_leaves_no_audit_entry(client_for, student, admin):
    student("Asha")
    college = Institution.objects.get()
    client_for(admin).delete(f"/admin/institutions/{college.pk}/")
    assert not AuditLog.objects.filter(action="institution.deleted").exists()


def test_settings(client_for, admin):
    staff = client_for(admin)
    staff.patch("/admin/settings/", {"registration_open": False, "announcement": "Maintenance on Sunday"})
    public = client_for().get("/settings/public/").data
    assert public == {"registration_open": False, "announcement": "Maintenance on Sunday"}


def test_dashboard_and_metrics(client_for, student, admin, past_session, project):
    asha, bala = student("Asha", offers={"Python": 3}), student("Bala", wants={"Python": 2})
    now = timezone.now()
    past_session(asha, bala, status="COMPLETED", ends_at=now)
    past_session(asha, bala, status="COMPLETED", ends_at=now)
    past_session(asha, bala)  # Not confirmed, so it does not count.
    solo = project(asha)
    solo.milestones.create(title="x", status="DONE", completed_at=now)
    type(solo).objects.filter(pk=solo.pk).update(status="COMPLETED", completed_at=now)
    last_month = local_today().replace(day=1) - timedelta(days=1)
    for user, day in ((asha, last_month), (bala, last_month), (asha, local_today())):
        ActivityDay.objects.get_or_create(user=user, date=day)

    data = client_for(admin).get("/admin/dashboard/").data
    assert data["totals"]["students"] == 2 and data["totals"]["completed_collaborations"] == 2
    assert data["colleges"] == [{"label": "TC", "value": 2}]
    assert data["skills"][0] == {"label": "Python", "offered": 1, "wanted": 1}
    month = data["metrics"]["months"][-1]
    assert month["successful_collaborations"] == 2 and month["registrations"] == 2
    assert month["retention_percent"] == 50
    assert data["metrics"]["repeat_collaboration_percent"] == 100
    assert len(client_for(admin).get("/admin/metrics/").data["months"]) == 12


def test_suspicious_activity(client_for, student, admin, past_session):
    from apps.reputation.models import Review

    asha, bala, carl = student("Asha"), student("Bala"), student("Carl")
    for _ in range(3):
        session = past_session(asha, bala, status="COMPLETED")
        for a, b in ((asha, bala), (bala, asha)):
            Review.objects.create(
                reviewer=a, reviewee=b, session=session, reliability=5, communication=5, skill_quality=5
            )
    for reporter in (asha, bala):
        report(client_for(reporter), "USER", carl.pk)
    signals = client_for(admin).get("/admin/suspicious/").data
    assert {s["kind"] for s in signals} == {"SESSION_BURST", "REVIEW_EXCHANGE", "MANY_REPORTS"}


def test_activity_is_recorded_once_a_day(client_for, student):
    client = client_for(student("Asha"))
    for _ in range(3):
        client.get("/auth/me/")
    assert ActivityDay.objects.count() == 1


def test_notifications(client_for, student):
    from apps.notifications.services import notify

    asha, bala = student("Asha"), student("Bala")
    first = notify(asha, "SYSTEM", "One")
    notify(asha, "SYSTEM", "Two")
    client = client_for(asha)
    assert client.get("/notifications/unread-count/").data == {"unread_count": 2}
    assert client_for(bala).post(f"/notifications/{first.pk}/read/").status_code == 404
    assert client.post(f"/notifications/{first.pk}/read/").data == {"unread_count": 1}
    assert client.get("/notifications/?unread=true").data["count"] == 1
    assert client.post("/notifications/read-all/").data == {"unread_count": 0}


def test_seed_commands_run(db):
    from django.core.management import call_command

    call_command("seed_directory", verbosity=0)
    call_command("seed_directory", verbosity=0)
    call_command("seed_demo", allow_production=True, verbosity=0)
    from apps.matching.models import Match

    assert Match.objects.count() > 5 and User.objects.filter(role="STUDENT").count() == 14
