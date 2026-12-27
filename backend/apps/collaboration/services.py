from datetime import timedelta

from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone

from apps.accounts.models import Block, User
from apps.core.dates import platform_tz
from apps.core.exceptions import DomainError, InvalidInput, NotAllowed
from apps.notifications.models import Notification
from apps.notifications.services import notify

from .models import CollaborationRequest, LearningSession

RequestStatus = CollaborationRequest.Status
SessionStatus = LearningSession.Status
Kind = Notification.Kind

ASK_AGAIN_AFTER = timedelta(days=7)
MIN_SESSION = timedelta(minutes=15)
MAX_SESSION = timedelta(hours=8)
MAX_AHEAD = timedelta(days=180)


# --- Connections -----------------------------------------------------------
def requests_between(a, b):
    return CollaborationRequest.objects.filter(Q(sender=a, recipient=b) | Q(sender=b, recipient=a))


def are_connected(a, b) -> bool:
    """Two people may chat and schedule once a request was accepted, or while they share a project."""
    from apps.projects.models import ProjectMember

    if requests_between(a, b).filter(status=RequestStatus.ACCEPTED).exists():
        return True
    return ProjectMember.objects.filter(
        user=a, project__in=ProjectMember.objects.filter(user=b).values("project")
    ).exists()


def check_can_contact(user, other):
    """Raise unless `user` may message or schedule with `other`."""
    if not other.is_active:
        raise DomainError("unavailable", "This person is no longer active on SkillSwap.")
    if Block.between(user, other):
        raise NotAllowed("You cannot contact this person.", "blocked")
    if not are_connected(user, other):
        raise NotAllowed("Connect with this student first.", "not_connected")


def connections(user):
    """Active people the user can chat and schedule with."""
    from apps.projects.models import ProjectMember

    accepted = CollaborationRequest.objects.filter(status=RequestStatus.ACCEPTED)
    projects = ProjectMember.objects.filter(user=user).values("project")
    return User.objects.reachable_for(user).filter(
        Q(pk__in=accepted.filter(sender=user).values("recipient"))
        | Q(pk__in=accepted.filter(recipient=user).values("sender"))
        | Q(pk__in=ProjectMember.objects.filter(project__in=projects).values("user"))
    )


def relationship(user, other) -> dict:
    pending = requests_between(user, other).filter(status=RequestStatus.PENDING).first()
    connected = are_connected(user, other)
    if connected:
        status = "CONNECTED"
    elif pending:
        status = "SENT" if pending.sender_id == user.pk else "RECEIVED"
    else:
        status = "NONE"
    return {
        "status": status,
        "request_id": pending.pk if pending else None,
        "can_message": connected and other.is_active and not Block.between(user, other),
    }


# --- Requests --------------------------------------------------------------
@transaction.atomic
def send_request(sender, *, recipient, kind, skill=None, offered_skill=None, message=""):
    if (
        not User.objects.reachable_for(sender)
        .filter(
            pk=recipient.pk, profile__onboarding_completed_at__isnull=False, email_verified_at__isnull=False
        )
        .exists()
    ):
        raise DomainError("unavailable", "This student cannot receive requests.", 404)
    if are_connected(sender, recipient):
        raise DomainError("already_connected", "You are already connected. Send a message instead.")

    if kind == CollaborationRequest.Kind.TEAM_UP:
        skill = offered_skill = None
    else:
        if not skill:
            raise InvalidInput("skill_id", "Choose the skill you want to learn.")
        if not recipient.profile.skills.filter(skill=skill, kind="OFFERED").exists():
            raise InvalidInput("skill_id", f"{recipient.full_name} does not offer this skill.")
        if kind == CollaborationRequest.Kind.SWAP:
            if not offered_skill:
                raise InvalidInput("offered_skill_id", "Choose the skill you offer in return.")
            if not sender.profile.skills.filter(skill=offered_skill, kind="OFFERED").exists():
                raise InvalidInput("offered_skill_id", "Add this skill to the skills you can teach first.")
        else:
            offered_skill = None

    earlier = requests_between(sender, recipient)
    pending = earlier.filter(status=RequestStatus.PENDING).first()
    if pending and pending.sender_id == sender.pk:
        raise DomainError("duplicate_request", "You already have a pending request with this student.")
    if pending:
        raise DomainError("reverse_request", "This student already sent you a request. Reply to it instead.")
    if earlier.filter(
        sender=sender, status=RequestStatus.REJECTED, responded_at__gt=timezone.now() - ASK_AGAIN_AFTER
    ).exists():
        raise DomainError("recently_declined", "This student recently declined. Try again in a week.")

    try:
        with transaction.atomic():
            request = CollaborationRequest.objects.create(
                sender=sender,
                recipient=recipient,
                kind=kind,
                skill=skill,
                offered_skill=offered_skill,
                message=message.strip(),
            )
    except IntegrityError as exc:  # Two requests at the same moment.
        raise DomainError(
            "duplicate_request", "You already have a pending request with this student."
        ) from exc
    summary = {
        "LEARN": f"{sender.full_name} wants to learn {skill} from you",
        "SWAP": f"{sender.full_name} wants to swap {offered_skill} for {skill}",
        "TEAM_UP": f"{sender.full_name} wants to team up with you",
    }[kind]
    notify(recipient, Kind.REQUEST_RECEIVED, summary, body=message, link="/requests", email=True)
    return request


def _lock_pending(request_id, **who) -> CollaborationRequest:
    """Load and lock. Raises DoesNotExist when the request is not this user's to act on."""
    request = (
        CollaborationRequest.objects.select_for_update(of=("self",))
        .select_related("sender", "recipient")
        .get(pk=request_id, **who)
    )
    if request.status != RequestStatus.PENDING:
        raise DomainError("not_pending", f"This request is already {request.get_status_display().lower()}.")
    return request


def _finish(request, status):
    request.status, request.responded_at = status, timezone.now()
    request.save(update_fields=["status", "responded_at", "updated_at"])
    return request


@transaction.atomic
def accept_request(user, request_id):
    from apps.messaging.services import get_or_create_direct

    request = _lock_pending(request_id, recipient=user)
    _finish(request, RequestStatus.ACCEPTED)
    conversation = get_or_create_direct(request.sender, request.recipient)
    notify(
        request.sender,
        Kind.REQUEST_ACCEPTED,
        f"{user.full_name} accepted your request",
        body="You can now chat and plan a session.",
        link=f"/messages/{conversation.pk}",
        email=True,
    )
    return request


@transaction.atomic
def reject_request(user, request_id):
    request = _finish(_lock_pending(request_id, recipient=user), RequestStatus.REJECTED)
    notify(
        request.sender,
        Kind.REQUEST_REJECTED,
        f"{user.full_name} declined your request",
        body="Other students are looking for the same thing. See your matches.",
        link="/matches",
    )
    return request


@transaction.atomic
def cancel_request(user, request_id):
    return _finish(_lock_pending(request_id, sender=user), RequestStatus.CANCELLED)


# --- Sessions --------------------------------------------------------------
def describe_time(session) -> str:
    return session.starts_at.astimezone(platform_tz()).strftime("%a %d %b, %I:%M %p")


def _check_times(starts_at, ends_at):
    if starts_at <= timezone.now():
        raise InvalidInput("starts_at", "Choose a time in the future.")
    if starts_at > timezone.now() + MAX_AHEAD:
        raise InvalidInput("starts_at", "Choose a time within the next six months.")
    if ends_at <= starts_at:
        raise InvalidInput("ends_at", "The session must end after it starts.")
    if not MIN_SESSION <= ends_at - starts_at <= MAX_SESSION:
        raise InvalidInput("ends_at", "A session lasts between 15 minutes and 8 hours.")


def _check_free(users, starts_at, ends_at, exclude=None):
    """Refuse a time that overlaps a scheduled session. Locks the users, so two bookings
    for one person cannot pass this check together."""
    ids = sorted(u.pk for u in users)
    list(User.objects.select_for_update().filter(pk__in=ids).order_by("pk").values_list("pk"))
    for person in users:
        clash = LearningSession.involving(person).filter(
            status=SessionStatus.ACCEPTED, starts_at__lt=ends_at, ends_at__gt=starts_at
        )
        if exclude:
            clash = clash.exclude(pk=exclude.pk)
        if clash.exists():
            raise DomainError("time_conflict", f"{person.full_name} already has a session at that time.")


@transaction.atomic
def propose_session(organizer, *, partner, skill, starts_at, ends_at, teaching="THEM", **fields):
    """`teaching` says who teaches: ME, THEM or BOTH."""
    check_can_contact(organizer, partner)
    _check_times(starts_at, ends_at)
    _check_free([organizer, partner], starts_at, ends_at)
    session = LearningSession.objects.create(
        organizer=organizer,
        partner=partner,
        skill=skill,
        starts_at=starts_at,
        ends_at=ends_at,
        teacher={"ME": organizer, "THEM": partner, "BOTH": None}[teaching],
        awaiting_response_from=partner,
        **fields,
    )
    notify(
        partner,
        Kind.SESSION_PROPOSED,
        f"{organizer.full_name} proposed a session on {skill.name}",
        body=describe_time(session),
        link="/sessions",
        email=True,
    )
    return session


def _lock_session(user, session_id, *allowed) -> LearningSession:
    session = (
        LearningSession.involving(user)
        .select_for_update(of=("self",))
        .select_related("organizer", "partner", "skill")
        .get(pk=session_id)
    )
    if session.status not in allowed:
        raise DomainError("wrong_state", f"This session is {session.get_status_display().lower()}.")
    return session


def _must_respond(user, session):
    if session.awaiting_response_from_id != user.pk:
        raise NotAllowed("You are waiting for the other person to reply.", "not_your_turn")


@transaction.atomic
def accept_session(user, session_id):
    session = _lock_session(user, session_id, SessionStatus.PROPOSED)
    _must_respond(user, session)
    check_can_contact(user, session.other(user))
    if session.starts_at <= timezone.now():
        raise DomainError("in_past", "This time has passed. Suggest a new one.")
    _check_free([session.organizer, session.partner], session.starts_at, session.ends_at, exclude=session)
    session.status, session.awaiting_response_from = SessionStatus.ACCEPTED, None
    session.save()
    notify(
        session.other(user),
        Kind.SESSION_UPDATE,
        f"{user.full_name} accepted your session",
        body=f"{session.topic}, {describe_time(session)}",
        link="/sessions",
        email=True,
    )
    return session


@transaction.atomic
def reject_session(user, session_id):
    session = _lock_session(user, session_id, SessionStatus.PROPOSED)
    _must_respond(user, session)
    session.status, session.awaiting_response_from = SessionStatus.REJECTED, None
    session.save()
    notify(
        session.other(user),
        Kind.SESSION_UPDATE,
        f"{user.full_name} declined your session",
        body=session.topic,
        link="/sessions",
    )
    return session


@transaction.atomic
def reschedule_session(user, session_id, *, starts_at, ends_at):
    """Either person can suggest a new time. The other person must accept it."""
    session = _lock_session(user, session_id, SessionStatus.PROPOSED, SessionStatus.ACCEPTED)
    if session.status == SessionStatus.ACCEPTED and session.starts_at <= timezone.now():
        raise DomainError("already_started", "This session has already started.")
    other = session.other(user)
    check_can_contact(user, other)
    _check_times(starts_at, ends_at)
    _check_free([session.organizer, session.partner], starts_at, ends_at, exclude=session)
    session.starts_at, session.ends_at = starts_at, ends_at
    session.status, session.awaiting_response_from = SessionStatus.PROPOSED, other
    session.reminder_sent_at = None
    session.save()
    notify(
        other,
        Kind.SESSION_PROPOSED,
        f"{user.full_name} suggested a new time",
        body=f"{session.topic}, {describe_time(session)}",
        link="/sessions",
        email=True,
    )
    return session


@transaction.atomic
def cancel_session(user, session_id):
    session = _lock_session(user, session_id, SessionStatus.PROPOSED, SessionStatus.ACCEPTED)
    if session.organizer_confirmed_at or session.partner_confirmed_at:
        raise DomainError("already_confirmed", "Someone already confirmed that this session took place.")
    session.status, session.awaiting_response_from = SessionStatus.CANCELLED, None
    session.save()
    notify(
        session.other(user),
        Kind.SESSION_UPDATE,
        f"{user.full_name} cancelled a session",
        body=f"{session.topic}, {describe_time(session)}",
        link="/sessions",
        email=True,
    )
    return session


@transaction.atomic
def confirm_session(user, session_id):
    """A session is completed when both people confirm that it took place."""
    from apps.reputation.services import refresh_score

    session = _lock_session(user, session_id, SessionStatus.ACCEPTED)
    now = timezone.now()
    if session.ends_at > now:
        raise DomainError("not_finished", "You can confirm the session after it ends.")
    field = "organizer_confirmed_at" if user.pk == session.organizer_id else "partner_confirmed_at"
    if getattr(session, field):
        raise DomainError("already_confirmed", "You already confirmed this session.")
    setattr(session, field, now)
    other = session.other(user)
    if session.organizer_confirmed_at and session.partner_confirmed_at:
        session.status, session.completed_at = SessionStatus.COMPLETED, now
        session.save()
        refresh_score(session.organizer)
        refresh_score(session.partner)
        notify(
            other,
            Kind.SESSION_UPDATE,
            f"Session with {user.full_name} completed",
            body="Leave feedback while it is fresh.",
            link="/sessions?tab=completed",
        )
    else:
        session.save()
        notify(
            other,
            Kind.SESSION_UPDATE,
            f"{user.full_name} confirmed your session",
            body=f"Confirm {session.topic} too, so that it counts for both of you.",
            link="/sessions",
        )
    return session


# --- Ending contact --------------------------------------------------------
def _cancel(requests, sessions):
    now = timezone.now()
    requests.filter(status=RequestStatus.PENDING).update(
        status=RequestStatus.CANCELLED, responded_at=now, updated_at=now
    )
    sessions.filter(status__in=[SessionStatus.PROPOSED, SessionStatus.ACCEPTED], ends_at__gt=now).update(
        status=SessionStatus.CANCELLED, awaiting_response_from=None, updated_at=now
    )


def cancel_all_between(a, b):
    from apps.projects.models import ProjectInvitation

    _cancel(requests_between(a, b), LearningSession.involving(a).filter(Q(organizer=b) | Q(partner=b)))
    ProjectInvitation.objects.filter(
        Q(user=a, project__lead=b) | Q(user=b, project__lead=a), status="PENDING"
    ).update(status="CANCELLED", responded_at=timezone.now())


def cancel_all_open(user):
    from apps.projects.models import ProjectInvitation

    _cancel(
        CollaborationRequest.objects.filter(Q(sender=user) | Q(recipient=user)),
        LearningSession.involving(user),
    )
    ProjectInvitation.objects.filter(user=user, status="PENDING").update(
        status="CANCELLED", responded_at=timezone.now()
    )
