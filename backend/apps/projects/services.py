from django.db import IntegrityError, transaction
from django.db.models import Count, Exists, OuterRef, Q
from django.utils import timezone

from apps.accounts.models import User
from apps.accounts.serializers import person_related
from apps.core.dates import local_today
from apps.core.exceptions import DomainError, InvalidInput, NotAllowed
from apps.notifications.models import Notification
from apps.notifications.services import notify

from .models import Contribution, Project, ProjectInvitation, ProjectMember, ProjectMilestone, ProjectSkill

Status = Project.Status
InviteStatus = ProjectInvitation.Status
InviteKind = ProjectInvitation.Kind
Kind = Notification.Kind

MAX_ACTIVE_PROJECTS = 10
# Allowed status changes. A completed project is final, because it is evidence.
TRANSITIONS = {
    Status.RECRUITING: {Status.IN_PROGRESS, Status.COMPLETED, Status.ARCHIVED},
    Status.IN_PROGRESS: {Status.RECRUITING, Status.COMPLETED, Status.ARCHIVED},
    Status.ARCHIVED: {Status.RECRUITING, Status.IN_PROGRESS},
    Status.COMPLETED: set(),
}


# --- Reading ---------------------------------------------------------------
def visible_projects(user):
    """Projects the user may open. Hidden and archived ones are for their members only."""
    is_member = Exists(ProjectMember.objects.filter(project=OuterRef("pk"), user=user))
    from apps.accounts.models import Block

    return Project.objects.filter(
        is_member | (Q(hidden_at__isnull=True) & ~Q(status=Status.ARCHIVED) & Q(lead__is_active=True))
    ).exclude(
        ~is_member
        & (
            Q(lead__in=Block.objects.filter(blocker=user).values("blocked"))
            | Q(lead__in=Block.objects.filter(blocked=user).values("blocker"))
        )
    )


def with_card_data(projects):
    return (
        projects.select_related(*person_related("lead"))
        .prefetch_related("required_skills__skill", "members")
        .annotate(
            milestone_count=Count("milestones", distinct=True),
            milestones_done=Count(
                "milestones", filter=Q(milestones__status=ProjectMilestone.Status.DONE), distinct=True
            ),
        )
    )


def for_project_cards(ids):
    return with_card_data(Project.objects.filter(pk__in=ids))


def url_for(project) -> str:
    return f"/projects/{project.pk}"


def workspace_url(project) -> str:
    return f"/projects/{project.pk}/workspace"


def _notify_team(project, actor, kind, title, **kwargs):
    for member in project.members.exclude(user=actor).select_related("user"):
        notify(member.user, kind, title, link=workspace_url(project), **kwargs)


# --- Guards ----------------------------------------------------------------
def lock_project(project_id) -> Project:
    return Project.objects.select_for_update(of=("self",)).select_related("lead").get(pk=project_id)


def check_lead(user, project):
    if project.lead_id != user.pk:
        raise NotAllowed("Only the project lead can do this.")


def check_member(user, project):
    if not project.members.filter(user=user).exists():
        raise NotAllowed("Only project members can do this.")


def check_open(project):
    if project.hidden_at:
        raise DomainError("project_hidden", "A moderator has hidden this project.")
    if project.status in (Status.COMPLETED, Status.ARCHIVED):
        raise DomainError("project_closed", f"This project is {project.get_status_display().lower()}.")


def _check_deadline(deadline):
    if deadline and deadline < local_today():
        raise InvalidInput("deadline", "Choose a date in the future.")


# --- Project lifecycle -----------------------------------------------------
def _set_skills(project, skills):
    if not skills:
        raise InvalidInput("skills", "Add at least one skill the project needs.")
    wanted = {item["skill"].pk: item["min_proficiency"] for item in skills}
    if len(wanted) != len(skills):
        raise InvalidInput("skills", "Each skill can be listed once.")
    project.required_skills.exclude(skill__in=wanted).delete()
    ProjectSkill.objects.bulk_create(
        [
            ProjectSkill(project=project, skill_id=skill, min_proficiency=level)
            for skill, level in wanted.items()
        ],
        update_conflicts=True,
        unique_fields=["project", "skill"],
        update_fields=["min_proficiency"],
    )


@transaction.atomic
def create_project(user, *, skills, lead_role="Project lead", **fields) -> Project:
    if user.projects_led.filter(status__in=[Status.RECRUITING, Status.IN_PROGRESS]).count() >= (
        MAX_ACTIVE_PROJECTS
    ):
        raise DomainError("too_many_projects", f"You can lead up to {MAX_ACTIVE_PROJECTS} active projects.")
    _check_deadline(fields.get("deadline"))
    project = Project.objects.create(lead=user, **fields)
    _set_skills(project, skills)
    ProjectMember.objects.create(project=project, user=user, role=lead_role)
    return project


@transaction.atomic
def update_project(user, project_id, *, skills=None, **fields) -> Project:
    project = lock_project(project_id)
    check_lead(user, project)
    # Links stay editable after completion, because a demo often moves.
    if set(fields) - {"repository_url", "demo_url"} or skills is not None:
        check_open(project)
    if "deadline" in fields and fields["deadline"] != project.deadline:
        _check_deadline(fields["deadline"])
    if fields.get("team_size", 99) < project.members.count():
        raise InvalidInput("team_size", "The team already has more members than that.")
    for name, value in fields.items():
        setattr(project, name, value)
    project.save()
    if skills is not None:
        _set_skills(project, skills)
    return project


@transaction.atomic
def delete_project(user, project_id):
    project = lock_project(project_id)
    check_lead(user, project)
    if project.status == Status.COMPLETED:
        raise DomainError("project_completed", "A completed project is part of the team's record.")
    if project.contributions.filter(confirmed_at__isnull=False).exclude(author=user).exists():
        raise DomainError("has_contributions", "Teammates have confirmed work here. Archive it instead.")
    for member in project.members.exclude(user=user).select_related("user"):
        notify(member.user, Kind.PROJECT_UPDATE, f"{project.title} was deleted by its lead", link="/projects")
    project.delete()


@transaction.atomic
def change_status(user, project_id, status) -> Project:
    from apps.reputation.services import refresh_score

    project = lock_project(project_id)
    check_lead(user, project)
    if project.hidden_at:
        check_open(project)
    if status not in TRANSITIONS[project.status]:
        raise DomainError(
            "wrong_state", f"A project that is {project.get_status_display().lower()} cannot change to this."
        )
    if status == Status.COMPLETED:
        if not project.milestones.filter(status=ProjectMilestone.Status.DONE).exists():
            raise DomainError("no_milestones", "Finish at least one milestone before completing the project.")
        project.completed_at = timezone.now()
    project.status = status
    project.save(update_fields=["status", "completed_at", "updated_at"])
    if status in (Status.COMPLETED, Status.ARCHIVED):
        project.invitations.filter(status=InviteStatus.PENDING).update(
            status=InviteStatus.CANCELLED, responded_at=timezone.now()
        )
    label = {
        "COMPLETED": "is complete. Leave feedback for your team",
        "ARCHIVED": "was archived",
        "IN_PROGRESS": "has started",
        "RECRUITING": "is looking for teammates",
    }[status]
    _notify_team(project, user, Kind.PROJECT_UPDATE, f"{project.title} {label}")
    if status == Status.COMPLETED:
        for member in project.members.select_related("user"):
            refresh_score(member.user)
    return project


@transaction.atomic
def hand_over_projects(user):
    """When a lead leaves SkillSwap, the longest-standing teammate takes over."""
    for project in user.projects_led.select_for_update():
        heir = project.members.exclude(user=user).select_related("user").first()
        if heir:
            project.lead = heir.user
            project.save(update_fields=["lead", "updated_at"])
            if project.status != Status.COMPLETED:
                notify(
                    heir.user,
                    Kind.PROJECT_UPDATE,
                    f"You now lead {project.title}",
                    link=workspace_url(project),
                )
        elif project.status != Status.COMPLETED:
            project.status = Status.ARCHIVED
            project.save(update_fields=["status", "updated_at"])
    user.project_memberships.exclude(project__status=Status.COMPLETED).delete()


# --- Membership ------------------------------------------------------------
def _check_can_join(project, user):
    check_open(project)
    if project.members.filter(user=user).exists():
        raise DomainError("already_member", f"{user.full_name} is already in this project.")
    if project.members.count() >= project.team_size:
        raise DomainError("team_full", "This team is full.")


def _create_invitation(project, user, kind, **fields):
    pending = project.invitations.filter(user=user, status=InviteStatus.PENDING).first()
    if pending:
        waiting = "an invitation" if pending.kind == InviteKind.INVITE else "a request to join"
        raise DomainError("duplicate_invitation", f"There is already {waiting} waiting for a reply.")
    try:
        with transaction.atomic():
            return ProjectInvitation.objects.create(project=project, user=user, kind=kind, **fields)
    except IntegrityError as exc:
        raise DomainError("duplicate_invitation", "There is already a pending request.") from exc


@transaction.atomic
def request_to_join(user, project_id, *, message="", role="") -> ProjectInvitation:
    project = lock_project(project_id)
    _check_can_join(project, user)
    if project.status != Status.RECRUITING:
        raise DomainError("not_recruiting", "This project is not looking for teammates right now.")
    item = _create_invitation(project, user, InviteKind.JOIN_REQUEST, message=message, role=role)
    notify(
        project.lead,
        Kind.PROJECT_JOIN_REQUEST,
        f"{user.full_name} wants to join {project.title}",
        body=message,
        link=workspace_url(project),
        email=True,
    )
    return item


@transaction.atomic
def invite(user, project_id, *, invitee, message="", role="") -> ProjectInvitation:
    project = lock_project(project_id)
    check_lead(user, project)
    if (
        not User.objects.reachable_for(user)
        .filter(
            pk=invitee.pk, profile__onboarding_completed_at__isnull=False, email_verified_at__isnull=False
        )
        .exists()
    ):
        raise DomainError("unavailable", "This student cannot be invited.", 404)
    _check_can_join(project, invitee)
    item = _create_invitation(project, invitee, InviteKind.INVITE, message=message, role=role)
    notify(
        invitee,
        Kind.PROJECT_INVITE,
        f"{user.full_name} invited you to {project.title}",
        body=message,
        link=url_for(project),
        email=True,
    )
    return item


def _lock_invitation(invitation_id) -> tuple[ProjectInvitation, Project]:
    # Project first, then invitation: the same order everywhere, so two actions cannot deadlock.
    found = ProjectInvitation.objects.only("project_id").get(pk=invitation_id)
    project = lock_project(found.project_id)
    item = (
        ProjectInvitation.objects.select_for_update(of=("self",)).select_related("user").get(pk=invitation_id)
    )
    return item, project


@transaction.atomic
def respond_to_invitation(user, invitation_id, action) -> ProjectInvitation:
    """accept, reject or cancel. Who may do what depends on who started it."""
    item, project = _lock_invitation(invitation_id)
    invited = item.kind == InviteKind.INVITE
    starter = project.lead_id if invited else item.user_id
    responder = item.user_id if invited else project.lead_id
    if user.pk not in (starter, responder):
        raise ProjectInvitation.DoesNotExist
    if user.pk != (starter if action == "cancel" else responder):
        raise NotAllowed()
    if item.status != InviteStatus.PENDING:
        raise DomainError("not_pending", f"This is already {item.get_status_display().lower()}.")

    if action == "accept":
        if not item.user.is_active:
            raise DomainError("unavailable", "This person is no longer active on SkillSwap.")
        _check_can_join(project, item.user)
        ProjectMember.objects.create(project=project, user=item.user, role=item.role or "Member")
    item.status = {
        "accept": InviteStatus.ACCEPTED,
        "reject": InviteStatus.REJECTED,
        "cancel": InviteStatus.CANCELLED,
    }[action]
    item.responded_at = timezone.now()
    item.save(update_fields=["status", "responded_at", "updated_at"])

    if action == "accept" and invited:
        _notify_team(project, user, Kind.PROJECT_UPDATE, f"{user.full_name} joined {project.title}")
    elif action == "accept":
        notify(
            item.user,
            Kind.PROJECT_UPDATE,
            f"You are now on the {project.title} team",
            link=workspace_url(project),
            email=True,
        )
    elif action == "reject":
        other = project.lead if invited else item.user
        what = "invitation to" if invited else "request to join"
        notify(
            other,
            Kind.PROJECT_UPDATE,
            f"{user.full_name} declined the {what} {project.title}",
            link=url_for(project),
        )
    return item


@transaction.atomic
def leave_project(user, project_id):
    project = lock_project(project_id)
    check_member(user, project)
    check_open(project)
    if project.lead_id == user.pk:
        raise DomainError("lead_cannot_leave", "Make someone else the lead first, or archive the project.")
    _remove_member(project, user)
    notify(
        project.lead,
        Kind.PROJECT_UPDATE,
        f"{user.full_name} left {project.title}",
        link=workspace_url(project),
    )


def _remove_member(project, user):
    project.members.filter(user=user).delete()
    project.milestones.filter(assignee=user).exclude(status=ProjectMilestone.Status.DONE).update(
        assignee=None
    )


@transaction.atomic
def remove_member(user, project_id, member_id):
    project = lock_project(project_id)
    check_lead(user, project)
    check_open(project)
    member = project.members.select_related("user").get(pk=member_id)
    if member.user_id == project.lead_id:
        raise DomainError("lead_cannot_leave", "The project lead cannot be removed.")
    _remove_member(project, member.user)
    notify(member.user, Kind.PROJECT_UPDATE, f"You were removed from {project.title}", link="/projects")


@transaction.atomic
def update_member(user, project_id, member_id, *, role=None, make_lead=False) -> ProjectMember:
    project = lock_project(project_id)
    check_lead(user, project)
    check_open(project)
    member = project.members.select_related("user").get(pk=member_id)
    if role:
        member.role = role
        member.save(update_fields=["role", "updated_at"])
    if make_lead and member.user_id != project.lead_id:
        if not member.user.is_active:
            raise DomainError("unavailable", "This person is no longer active on SkillSwap.")
        project.lead = member.user
        project.save(update_fields=["lead", "updated_at"])
        notify(member.user, Kind.PROJECT_UPDATE, f"You now lead {project.title}", link=workspace_url(project))
    return member


# --- Milestones ------------------------------------------------------------
def _check_assignee(project, fields):
    assignee = fields.get("assignee")
    if assignee and not project.members.filter(user=assignee).exists():
        raise InvalidInput("assignee_id", "Choose someone on the team.")


@transaction.atomic
def save_milestone(user, project_id, milestone_id=None, **fields) -> ProjectMilestone:
    """Create a milestone, or update one when milestone_id is given."""
    project = lock_project(project_id)
    check_member(user, project)
    check_open(project)
    _check_assignee(project, fields)
    milestone = project.milestones.get(pk=milestone_id) if milestone_id else ProjectMilestone(project=project)
    before = milestone.status if milestone_id else None
    for name, value in fields.items():
        setattr(milestone, name, value)
    done = milestone.status == ProjectMilestone.Status.DONE
    milestone.completed_at = (milestone.completed_at or timezone.now()) if done else None
    milestone.save()
    if before is None:
        title = f"New milestone in {project.title}"
    elif milestone.status != before:
        title = f"Milestone {milestone.get_status_display().lower()} in {project.title}"
    else:
        return milestone
    _notify_team(project, user, Kind.MILESTONE_UPDATE, title, body=milestone.title)
    return milestone


@transaction.atomic
def delete_milestone(user, project_id, milestone_id):
    project = lock_project(project_id)
    check_lead(user, project)
    check_open(project)
    project.milestones.get(pk=milestone_id).delete()


# --- Contributions ---------------------------------------------------------
@transaction.atomic
def add_contribution(user, project_id, *, skills=(), **fields) -> Contribution:
    project = lock_project(project_id)
    check_member(user, project)
    if project.status == Status.ARCHIVED or project.hidden_at:
        check_open(project)
    contribution = Contribution.objects.create(project=project, author=user, **fields)
    contribution.skills.set(skills)
    _notify_team(
        project,
        user,
        Kind.PROJECT_UPDATE,
        f"{user.full_name} logged work in {project.title}",
        body=f"Confirm it if you saw it happen: {contribution.title}",
    )
    return contribution


@transaction.atomic
def confirm_contribution(user, project_id, contribution_id) -> Contribution:
    from apps.reputation.services import refresh_score

    project = lock_project(project_id)
    check_member(user, project)
    contribution = project.contributions.select_related("author").get(pk=contribution_id)
    if contribution.author_id == user.pk:
        raise NotAllowed("A teammate has to confirm your work.", "own_contribution")
    if contribution.confirmed_at:
        raise DomainError("already_confirmed", "This work is already confirmed.")
    contribution.confirmed_by, contribution.confirmed_at = user, timezone.now()
    contribution.save(update_fields=["confirmed_by", "confirmed_at", "updated_at"])
    refresh_score(contribution.author)
    notify(
        contribution.author,
        Kind.PROJECT_UPDATE,
        f"{user.full_name} confirmed your work",
        body=contribution.title,
        link=workspace_url(project),
    )
    return contribution


@transaction.atomic
def delete_contribution(user, project_id, contribution_id):
    contribution = Contribution.objects.get(pk=contribution_id, project=project_id, author=user)
    if contribution.confirmed_at:
        raise DomainError("already_confirmed", "Confirmed work cannot be deleted.")
    contribution.delete()
