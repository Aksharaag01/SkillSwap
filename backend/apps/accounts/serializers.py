from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import User


class PersonSerializer(serializers.ModelSerializer):
    """The public summary of a person. Never add an email address here.

    Load users with select_related("profile__institution", "profile__department").
    """

    handle = serializers.SerializerMethodField()
    avatar = serializers.SerializerMethodField()
    college = serializers.SerializerMethodField()
    department = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "full_name", "handle", "avatar", "college", "department"]
        read_only_fields = fields

    def _profile(self, user):
        return getattr(user, "profile", None)

    @extend_schema_field(serializers.CharField(allow_null=True))
    def get_handle(self, user):
        profile = self._profile(user)
        return profile.handle if profile else None

    @extend_schema_field(serializers.CharField(allow_null=True))
    def get_avatar(self, user):
        profile = self._profile(user)
        return profile.avatar.url if profile and profile.avatar else None

    def get_college(self, user) -> str:
        profile = self._profile(user)
        if not profile or not profile.institution:
            return ""
        return profile.institution.short_name or profile.institution.name

    def get_department(self, user) -> str:
        profile = self._profile(user)
        return profile.department.name if profile and profile.department else ""


PERSON_RELATED = ("profile__institution", "profile__department")


def person_related(*fields: str) -> list[str]:
    """select_related paths for each user field: person_related("sender")."""
    return [f"{field}__{path}" for field in fields for path in PERSON_RELATED]


class MeSerializer(PersonSerializer):
    email_verified = serializers.SerializerMethodField()
    onboarded = serializers.SerializerMethodField()
    college_verified = serializers.SerializerMethodField()

    class Meta(PersonSerializer.Meta):
        fields = [
            *PersonSerializer.Meta.fields,
            "email",
            "role",
            "email_verified",
            "onboarded",
            "college_verified",
        ]
        read_only_fields = fields

    def get_email_verified(self, user) -> bool:
        return bool(user.email_verified_at)

    def get_onboarded(self, user) -> bool:
        profile = self._profile(user)
        return bool(profile and profile.onboarding_completed_at)

    def get_college_verified(self, user) -> bool:
        profile = self._profile(user)
        return bool(profile and profile.college_verified_at)


class RegisterSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=120, min_length=2)
    email = serializers.EmailField()
    password = serializers.CharField(max_length=128, trim_whitespace=False, write_only=True)


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(max_length=128, trim_whitespace=False, write_only=True)


class TokenSerializer(serializers.Serializer):
    token = serializers.CharField(max_length=1000)


class EmailSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ResetPasswordSerializer(serializers.Serializer):
    uid = serializers.CharField(max_length=100)
    token = serializers.CharField(max_length=200)
    password = serializers.CharField(max_length=128, trim_whitespace=False)


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(max_length=128, trim_whitespace=False)
    new_password = serializers.CharField(max_length=128, trim_whitespace=False)


class PasswordSerializer(serializers.Serializer):
    password = serializers.CharField(max_length=128, trim_whitespace=False)


class UserIdSerializer(serializers.Serializer):
    user_id = serializers.UUIDField()
