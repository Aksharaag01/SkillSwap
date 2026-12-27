from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.institutions.models import Department, Institution
from apps.institutions.serializers import DepartmentSerializer, InstitutionSerializer

from . import services
from .models import Availability, Interest, StudentProfile, VerificationRequest


class InterestSerializer(serializers.ModelSerializer):
    class Meta:
        model = Interest
        fields = ["id", "name"]


class AvailabilitySerializer(serializers.ModelSerializer):
    class Meta:
        model = Availability
        fields = ["weekday", "start_time", "end_time"]


class AvailabilityUpdateSerializer(serializers.Serializer):
    slots = AvailabilitySerializer(many=True)


class CompletionStepSerializer(serializers.Serializer):
    key = serializers.CharField()
    label = serializers.CharField()
    done = serializers.BooleanField()


class CompletionSerializer(serializers.Serializer):
    percent = serializers.IntegerField()
    steps = CompletionStepSerializer(many=True)


class ProfileSerializer(serializers.ModelSerializer):
    """The student's own profile, including private fields."""

    full_name = serializers.CharField(source="user.full_name", max_length=120, min_length=2)
    institution = InstitutionSerializer(read_only=True)
    institution_id = serializers.PrimaryKeyRelatedField(
        source="institution",
        queryset=Institution.objects.filter(is_active=True),
        write_only=True,
    )
    department = DepartmentSerializer(read_only=True)
    department_id = serializers.PrimaryKeyRelatedField(
        source="department", queryset=Department.objects.all(), write_only=True
    )
    interests = InterestSerializer(many=True, read_only=True)
    interest_ids = serializers.PrimaryKeyRelatedField(
        source="interests", queryset=Interest.objects.all(), many=True, write_only=True
    )
    goals = serializers.ListField(
        child=serializers.ChoiceField(choices=StudentProfile.Goal.choices), max_length=6, required=False
    )
    availability = AvailabilitySerializer(many=True, read_only=True)
    completion = serializers.SerializerMethodField()

    class Meta:
        model = StudentProfile
        fields = [
            "id",
            "handle",
            "full_name",
            "avatar",
            "bio",
            "institution",
            "institution_id",
            "department",
            "department_id",
            "academic_year",
            "college_email",
            "college_verified_at",
            "interests",
            "interest_ids",
            "github_url",
            "linkedin_url",
            "website_url",
            "goals",
            "collaboration_mode",
            "commitment",
            "is_discoverable",
            "email_notifications",
            "onboarding_completed_at",
            "availability",
            "completion",
        ]
        read_only_fields = [
            "id",
            "handle",
            "avatar",
            "college_email",
            "college_verified_at",
            "onboarding_completed_at",
        ]

    def validate_goals(self, goals):
        return sorted(set(goals))

    @extend_schema_field(CompletionSerializer)
    def get_completion(self, profile):
        return services.completion(profile)

    def update(self, profile, validated_data):
        user = validated_data.pop("user", {})
        return services.update_profile(profile, full_name=user.get("full_name"), **validated_data)


class AvatarSerializer(serializers.Serializer):
    avatar = serializers.FileField()


class CollegeEmailSerializer(serializers.Serializer):
    email = serializers.EmailField()


class VerificationSerializer(serializers.ModelSerializer):
    institution = serializers.CharField(source="institution.name", read_only=True)

    class Meta:
        model = VerificationRequest
        fields = ["id", "institution", "note", "status", "decision_note", "created_at", "reviewed_at"]
        read_only_fields = fields


class VerificationSubmitSerializer(serializers.Serializer):
    document = serializers.FileField()
    note = serializers.CharField(max_length=300, required=False, allow_blank=True, default="")
