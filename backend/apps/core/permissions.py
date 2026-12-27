from rest_framework.permissions import BasePermission

from apps.accounts.models import User


class IsStudent(BasePermission):
    message = "Only students can do this."

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == User.Role.STUDENT


class IsVerifiedStudent(IsStudent):
    """A student who confirmed their email and finished onboarding."""

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        if not request.user.email_verified_at:
            self.message = "Confirm your email address first."
            return False
        if not request.user.profile.onboarding_completed_at:
            self.message = "Finish setting up your profile first."
            return False
        return True


class IsPlatformAdmin(BasePermission):
    message = "Only platform administrators can do this."

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == User.Role.PLATFORM_ADMIN


class IsAnyAdmin(BasePermission):
    message = "Only administrators can do this."

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in (
            User.Role.PLATFORM_ADMIN,
            User.Role.COLLEGE_ADMIN,
        )
