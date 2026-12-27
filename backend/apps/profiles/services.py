from django.core import signing
from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.crypto import get_random_string
from django.utils.text import slugify

from apps.accounts.models import User
from apps.core.exceptions import DomainError, InvalidInput, NotAllowed
from apps.core.files import check_document, process_avatar
from apps.institutions.models import InstitutionDomain
from apps.notifications.models import Notification
from apps.notifications.services import notify, queue_email

from .models import Availability, StudentProfile, VerificationRequest

COLLEGE_EMAIL_SALT = "profiles.college-email"
COLLEGE_EMAIL_MAX_AGE = 60 * 60 * 48
MAX_SLOTS = 28

# A change to one of these fields can change match scores.
MATCHING_FIELDS = {"goals", "interests", "collaboration_mode", "commitment", "institution", "is_discoverable"}


def create_profile(user) -> StudentProfile:
    from apps.portfolios.models import Portfolio

    base = slugify(user.full_name)[:45] or "student"
    handle = base
    while StudentProfile.objects.filter(handle=handle).exists():
        handle = f"{base}-{get_random_string(5, 'abcdefghjkmnpqrstuvwxyz23456789')}"
    profile = StudentProfile.objects.create(user=user, handle=handle)
    Portfolio.objects.create(student=profile)
    return profile


def mark_stale(profile):
    """Match results for this student are out of date. Refresh them in the background."""
    from apps.matching.tasks import refresh_matches

    StudentProfile.objects.filter(pk=profile.pk).update(matches_stale=True)
    transaction.on_commit(lambda: refresh_matches.delay(str(profile.pk)))


@transaction.atomic
def update_profile(profile, *, full_name=None, **fields) -> StudentProfile:
    interests = fields.pop("interests", None)
    changed = set(fields)
    if full_name:
        profile.user.full_name = full_name
        profile.user.save(update_fields=["full_name", "updated_at"])
    if "institution" in fields and fields["institution"] != profile.institution:
        # Proof of enrolment belongs to one college.
        profile.college_verified_at = None
        profile.college_email = ""
        profile.verification_requests.filter(status=VerificationRequest.Status.PENDING).delete()
    for name, value in fields.items():
        setattr(profile, name, value)
    profile.save()
    if interests is not None:
        profile.interests.set(interests)
        changed.add("interests")
    if "institution" in changed and profile.user.email_verified_at:
        verify_college_by_email(profile, profile.user.email)
    if changed & MATCHING_FIELDS:
        mark_stale(profile)
    return profile


@transaction.atomic
def set_avatar(profile, upload):
    image = process_avatar(upload)
    remove_avatar(profile)
    profile.avatar.save(image.name, image, save=True)


@transaction.atomic
def remove_avatar(profile):
    if profile.avatar:
        old = profile.avatar
        storage, name = old.storage, old.name
        profile.avatar = ""
        profile.save(update_fields=["avatar", "updated_at"])
        transaction.on_commit(lambda: storage.delete(name))


@transaction.atomic
def set_availability(profile, slots):
    """Replace the weekly availability. Slots on one day may not overlap."""
    if len(slots) > MAX_SLOTS:
        raise InvalidInput("slots", f"Add at most {MAX_SLOTS} time slots.")
    ordered = sorted(slots, key=lambda s: (s["weekday"], s["start_time"]))
    for slot in ordered:
        if slot["end_time"] <= slot["start_time"]:
            raise InvalidInput("slots", "Each slot must end after it starts.")
    for first, second in zip(ordered, ordered[1:], strict=False):
        if first["weekday"] == second["weekday"] and second["start_time"] < first["end_time"]:
            day = Availability.Weekday(first["weekday"]).label
            raise InvalidInput("slots", f"Two slots overlap on {day}.")
    profile.availability.all().delete()
    Availability.objects.bulk_create(Availability(profile=profile, **slot) for slot in ordered)
    mark_stale(profile)


def completion(profile) -> dict:
    """Profile completion, with what is still missing. Expects skills to be cheap to count."""
    steps = [
        (
            "college",
            "Choose your college, branch and year",
            bool(profile.institution_id and profile.department_id and profile.academic_year),
        ),
        ("bio", "Write a short bio", len(profile.bio) >= 30),
        ("avatar", "Add a profile picture", bool(profile.avatar)),
        ("skills_offered", "Add a skill you can teach", profile.skills.filter(kind="OFFERED").exists()),
        ("skills_wanted", "Add a skill you want to learn", profile.skills.filter(kind="WANTED").exists()),
        ("goals", "Choose your goals", bool(profile.goals)),
        ("availability", "Set your weekly availability", profile.availability.exists()),
        ("links", "Add your GitHub or LinkedIn profile", bool(profile.github_url or profile.linkedin_url)),
        ("email", "Confirm your email address", bool(profile.user.email_verified_at)),
        ("college_verified", "Verify your college", bool(profile.college_verified_at)),
    ]
    done = sum(ok for _, _, ok in steps)
    return {
        "percent": round(100 * done / len(steps)),
        "steps": [{"key": key, "label": label, "done": ok} for key, label, ok in steps],
    }


def complete_onboarding(profile):
    if not (profile.institution_id and profile.department_id and profile.academic_year):
        raise InvalidInput("institution", "Choose your college, branch and year first.")
    if not profile.skills.exists():
        raise InvalidInput("skills", "Add at least one skill you can teach or want to learn.")
    if not profile.onboarding_completed_at:
        profile.onboarding_completed_at = timezone.now()
        profile.save(update_fields=["onboarding_completed_at", "updated_at"])
    mark_stale(profile)


# --- College verification --------------------------------------------------
def _institution_for(email):
    domain = email.rsplit("@", 1)[-1].lower()
    parts = domain.split(".")
    # cse.iitb.ac.in belongs to iitb.ac.in.
    candidates = [".".join(parts[i:]) for i in range(len(parts) - 1)]
    match = (
        InstitutionDomain.objects.filter(domain__in=candidates, institution__is_active=True)
        .select_related("institution")
        .order_by("-domain")
        .first()
    )
    return match.institution if match else None


def verify_college_by_email(profile, email) -> bool:
    """Verify enrolment when a *confirmed* email address belongs to the chosen college."""
    institution = _institution_for(email)
    if not institution or profile.institution_id not in (None, institution.pk):
        return False
    profile.institution = institution
    profile.college_email = email
    profile.college_verified_at = timezone.now()
    profile.save(update_fields=["institution", "college_email", "college_verified_at", "updated_at"])
    return True


def request_college_email(profile, email):
    if not profile.institution_id:
        raise InvalidInput("email", "Choose your college first.")
    institution = _institution_for(email)
    if not institution or institution.pk != profile.institution_id:
        raise InvalidInput(
            "email", f"This address is not a known {profile.institution.name} address. Upload proof instead."
        )
    _check_college_email_free(profile, email)
    token = signing.dumps({"profile": str(profile.pk), "email": email.lower()}, salt=COLLEGE_EMAIL_SALT)
    queue_email(
        email,
        "Confirm your college email",
        [
            f"Confirm that {profile.user.full_name} studies at {profile.institution.name}.",
            "The link works for 48 hours.",
        ],
        link=f"/verify-college?token={token}",
        link_label="Confirm college email",
    )


def _check_college_email_free(profile, email):
    taken = StudentProfile.objects.filter(college_email__iexact=email, college_verified_at__isnull=False)
    if (
        taken.exclude(pk=profile.pk).exists()
        or User.objects.filter(email=email.lower()).exclude(pk=profile.user_id).exists()
    ):
        raise InvalidInput("email", "Another account already uses this address.")


@transaction.atomic
def confirm_college_email(token):
    try:
        data = signing.loads(token, salt=COLLEGE_EMAIL_SALT, max_age=COLLEGE_EMAIL_MAX_AGE)
        profile = StudentProfile.objects.select_for_update().get(pk=data["profile"], user__is_active=True)
    except (signing.BadSignature, StudentProfile.DoesNotExist, KeyError, TypeError) as exc:
        raise DomainError("invalid_token", "This link is invalid or has expired.", 400) from exc
    _check_college_email_free(profile, data["email"])
    if not verify_college_by_email(profile, data["email"]):
        raise DomainError("invalid_token", "Your college changed after this link was sent.", 400)


@transaction.atomic
def submit_verification(profile, *, document, note="") -> VerificationRequest:
    if profile.college_verified_at:
        raise DomainError("already_verified", "Your college is already verified.")
    if not profile.institution_id:
        raise InvalidInput("document", "Choose your college first.")
    file = check_document(document)
    try:
        with transaction.atomic():
            return VerificationRequest.objects.create(
                profile=profile, institution=profile.institution, document=file, note=note
            )
    except IntegrityError as exc:
        raise DomainError("already_pending", "Your proof is already waiting for review.") from exc


def verification_queue(admin):
    """What an administrator may review. College admins see their own campus only."""
    queryset = VerificationRequest.objects.select_related("profile__user", "institution", "reviewed_by")
    if admin.role == User.Role.COLLEGE_ADMIN:
        queryset = queryset.filter(institution__admins__user=admin)
    return queryset


@transaction.atomic
def decide_verification(admin, request_id, *, approve: bool, note="") -> VerificationRequest:
    from apps.moderation.services import audit

    item = verification_queue(admin).select_for_update(of=("self",)).get(pk=request_id)
    if item.status != VerificationRequest.Status.PENDING:
        raise DomainError("already_decided", "This request was already reviewed.")
    if not approve and not note:
        raise InvalidInput("note", "Tell the student what to fix.")
    if item.profile.user_id == admin.pk:
        raise NotAllowed()
    status = VerificationRequest.Status
    item.status = status.APPROVED if approve else status.REJECTED
    item.decision_note, item.reviewed_by, item.reviewed_at = note, admin, timezone.now()
    item.save()
    # The document has served its purpose. Do not keep identity papers.
    storage, name = item.document.storage, item.document.name
    transaction.on_commit(lambda: storage.delete(name))
    if approve:
        StudentProfile.objects.filter(pk=item.profile_id).update(college_verified_at=timezone.now())
    notify(
        item.profile.user,
        Notification.Kind.VERIFICATION,
        "Your college is verified" if approve else "We could not verify your college",
        body=note or f"You are now a verified student of {item.institution.name}.",
        link="/settings",
        email=True,
    )
    audit(
        admin, "verification.approved" if approve else "verification.rejected", item.profile.user, note=note
    )
    return item
