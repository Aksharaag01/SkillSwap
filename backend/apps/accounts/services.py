from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core import signing
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

from apps.core import realtime
from apps.core.exceptions import DomainError, InvalidInput, NotAllowed
from apps.notifications.services import queue_email

from .models import Block, User

EMAIL_SALT = "accounts.verify-email"


def check_password_strength(password, user=None, field="password"):
    try:
        validate_password(password, user)
    except ValidationError as exc:
        raise InvalidInput(field, " ".join(exc.messages)) from exc


@transaction.atomic
def register(*, email, password, full_name) -> User:
    from apps.moderation.models import PlatformSettings
    from apps.profiles.services import create_profile

    if not PlatformSettings.load().registration_open:
        raise DomainError("registration_closed", "New registrations are paused right now.", 403)
    email = User.objects.normalize_email(email)
    check_password_strength(password, User(email=email, full_name=full_name))
    if User.objects.filter(email=email).exists():
        raise InvalidInput("email", "An account with this email already exists. Log in instead.")
    try:
        with transaction.atomic():
            user = User.objects.create_user(email=email, password=password, full_name=full_name)
    except IntegrityError as exc:
        raise InvalidInput("email", "An account with this email already exists. Log in instead.") from exc
    create_profile(user)
    send_verification_email(user)
    return user


def log_in(request, *, email, password) -> User:
    user = authenticate(request, username=email, password=password)
    if user:
        return user
    suspended = User.objects.filter(
        email=User.objects.normalize_email(email), is_active=False, deleted_at__isnull=True
    ).first()
    if suspended and suspended.check_password(password):
        reason = f" Reason: {suspended.suspended_reason}" if suspended.suspended_reason else ""
        raise DomainError("account_suspended", f"This account is suspended.{reason}", 403)
    raise DomainError("invalid_credentials", "The email or password is incorrect.", 400)


# --- Email verification ----------------------------------------------------
def send_verification_email(user):
    token = signing.dumps({"user": str(user.pk), "email": user.email}, salt=EMAIL_SALT)
    queue_email(
        user.email,
        "Confirm your email address",
        [
            f"Hi {user.full_name}, confirm this address to start connecting with other students.",
            "The link works for 48 hours. If you did not create an account, ignore this email.",
        ],
        link=f"/verify-email?token={token}",
        link_label="Confirm email",
    )


@transaction.atomic
def verify_email(token) -> User:
    from apps.profiles.services import mark_stale, verify_college_by_email

    try:
        data = signing.loads(token, salt=EMAIL_SALT, max_age=settings.EMAIL_VERIFICATION_MAX_AGE)
        user = User.objects.select_for_update().get(pk=data["user"], email=data["email"], is_active=True)
    except (signing.BadSignature, User.DoesNotExist, KeyError, TypeError) as exc:
        raise DomainError("invalid_token", "This link is invalid or has expired.", 400) from exc
    if not user.email_verified_at:
        user.email_verified_at = timezone.now()
        user.save(update_fields=["email_verified_at", "updated_at"])
        if user.role == User.Role.STUDENT:
            verify_college_by_email(user.profile, user.email)
            mark_stale(user.profile)
    return user


# --- Passwords -------------------------------------------------------------
def request_password_reset(email):
    """Always succeeds, so the response never reveals whether an account exists."""
    user = User.objects.filter(email=User.objects.normalize_email(email), is_active=True).first()
    if not user:
        return
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    queue_email(
        user.email,
        "Reset your password",
        [
            "Choose a new password with the link below. It works once, for one hour.",
            "If you did not ask for this, ignore this email. Your password has not changed.",
        ],
        link=f"/reset-password?uid={uid}&token={token}",
        link_label="Choose a new password",
    )


def reset_password(*, uid, token, password):
    try:
        user = User.objects.get(pk=force_str(urlsafe_base64_decode(uid)), is_active=True)
    except (User.DoesNotExist, ValueError, ValidationError) as exc:
        raise DomainError("invalid_token", "This link is invalid or has expired.", 400) from exc
    if not default_token_generator.check_token(user, token):
        raise DomainError("invalid_token", "This link is invalid or has expired.", 400)
    set_password(user, password)


def change_password(user, *, current_password, new_password):
    if not user.check_password(current_password):
        raise InvalidInput("current_password", "Your current password is incorrect.")
    set_password(user, new_password, field="new_password")


def set_password(user, password, field="password"):
    """A new password hash ends every other session for the user."""
    check_password_strength(password, user, field)
    user.set_password(password)
    user.save(update_fields=["password", "updated_at"])
    realtime.disconnect(user.pk)


# --- Blocking --------------------------------------------------------------
@transaction.atomic
def block_user(user, target):
    """Block both ways: no matches, requests, invitations or messages between the two."""
    from apps.collaboration.services import cancel_all_between
    from apps.matching.services import remove_pair

    if user.pk == target.pk:
        raise DomainError("invalid", "You cannot block yourself.", 400)
    if target.role == User.Role.PLATFORM_ADMIN:
        raise NotAllowed("You cannot block an administrator.")
    Block.objects.get_or_create(blocker=user, blocked=target)
    cancel_all_between(user, target)
    remove_pair(user, target)


def unblock_user(user, target_id):
    from apps.profiles.services import mark_stale

    Block.objects.filter(blocker=user, blocked_id=target_id).delete()
    if hasattr(user, "profile"):
        mark_stale(user.profile)


# --- Leaving ---------------------------------------------------------------
@transaction.atomic
def delete_account(user, *, password):
    """Anonymise. Shared history such as chats and finished projects stays for the other people."""
    from apps.collaboration.services import cancel_all_open
    from apps.projects.services import hand_over_projects

    if not user.check_password(password):
        raise InvalidInput("password", "Your password is incorrect.")
    if user.role == User.Role.PLATFORM_ADMIN:
        raise NotAllowed("Another administrator must remove an administrator account.")
    cancel_all_open(user)
    hand_over_projects(user)
    if hasattr(user, "profile"):
        files = [r.document for r in user.profile.verification_requests.all()]
        if user.profile.avatar:
            files.append(user.profile.avatar)
        user.profile.delete()
        transaction.on_commit(lambda: [f.delete(save=False) for f in files])
    user.notifications.all().delete()
    user.email = f"deleted-{user.pk}@deleted.invalid"
    user.full_name = "Former member"
    user.is_active = False
    user.deleted_at = timezone.now()
    user.set_unusable_password()
    user.save()
    realtime.disconnect(user.pk)
