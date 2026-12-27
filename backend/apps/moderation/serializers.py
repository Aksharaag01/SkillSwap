from rest_framework import serializers

from apps.accounts.serializers import PersonSerializer
from apps.portfolios.models import Achievement
from apps.profiles.models import VerificationRequest
from apps.skills.models import Skill, SkillCategory

from .models import AuditLog, PlatformSettings, Report


class ReportCreateSerializer(serializers.Serializer):
    target_type = serializers.ChoiceField(choices=Report.Target.choices)
    target_id = serializers.UUIDField()
    reason = serializers.ChoiceField(choices=Report.Reason.choices)
    details = serializers.CharField(max_length=1000, required=False, allow_blank=True, default="")


class AdminPersonSerializer(PersonSerializer):
    class Meta(PersonSerializer.Meta):
        fields = [*PersonSerializer.Meta.fields, "email", "is_active"]
        read_only_fields = fields


class ReportSerializer(serializers.ModelSerializer):
    reporter = AdminPersonSerializer(read_only=True)
    reported_user = AdminPersonSerializer(read_only=True)

    class Meta:
        model = Report
        fields = [
            "id",
            "reporter",
            "reported_user",
            "target_type",
            "target_id",
            "snapshot",
            "reason",
            "details",
            "status",
            "resolution_note",
            "created_at",
            "resolved_at",
        ]
        read_only_fields = fields


class ResolveSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=["DISMISS", "WARN", "HIDE_CONTENT", "SUSPEND"])
    note = serializers.CharField(max_length=300, required=False, allow_blank=True, default="")


class AdminUserSerializer(AdminPersonSerializer):
    college_verified = serializers.SerializerMethodField()
    open_reports = serializers.IntegerField(read_only=True)

    class Meta(AdminPersonSerializer.Meta):
        fields = [
            *AdminPersonSerializer.Meta.fields,
            "role",
            "email_verified_at",
            "last_seen_at",
            "created_at",
            "suspended_reason",
            "college_verified",
            "open_reports",
        ]
        read_only_fields = fields

    def get_college_verified(self, user) -> bool:
        profile = getattr(user, "profile", None)
        return bool(profile and profile.college_verified_at)


class UserStatusSerializer(serializers.Serializer):
    is_active = serializers.BooleanField()
    reason = serializers.CharField(max_length=300, required=False, allow_blank=True, default="")


class DecisionSerializer(serializers.Serializer):
    approve = serializers.BooleanField()
    note = serializers.CharField(max_length=300, required=False, allow_blank=True, default="")


class AdminVerificationSerializer(serializers.ModelSerializer):
    person = AdminPersonSerializer(source="profile.user", read_only=True)
    institution = serializers.CharField(source="institution.name", read_only=True)
    has_document = serializers.SerializerMethodField()

    class Meta:
        model = VerificationRequest
        fields = [
            "id",
            "person",
            "institution",
            "note",
            "status",
            "decision_note",
            "has_document",
            "created_at",
            "reviewed_at",
        ]
        read_only_fields = fields

    def get_has_document(self, item) -> bool:
        return item.status == VerificationRequest.Status.PENDING


class AdminAchievementSerializer(serializers.ModelSerializer):
    person = AdminPersonSerializer(source="student.user", read_only=True)

    class Meta:
        model = Achievement
        fields = [
            "id",
            "person",
            "title",
            "issuer",
            "achieved_on",
            "proof_url",
            "status",
            "decision_note",
            "updated_at",
        ]
        read_only_fields = fields


class AdminSkillSerializer(serializers.ModelSerializer):
    category_id = serializers.PrimaryKeyRelatedField(source="category", queryset=SkillCategory.objects.all())
    category = serializers.CharField(source="category.name", read_only=True)
    student_count = serializers.IntegerField(read_only=True, default=0)
    question_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Skill
        fields = ["id", "name", "category", "category_id", "is_active", "student_count", "question_count"]

    def validate_name(self, name):
        others = Skill.objects.exclude(pk=self.instance.pk) if self.instance else Skill.objects.all()
        if others.filter(name__iexact=name).exists():
            raise serializers.ValidationError("This skill already exists.")
        return name


class AuditLogSerializer(serializers.ModelSerializer):
    actor = serializers.CharField(source="actor.full_name", default="Removed administrator", read_only=True)

    class Meta:
        model = AuditLog
        fields = ["id", "actor", "action", "target_type", "target_label", "details", "created_at"]
        read_only_fields = fields


class SuspiciousSerializer(serializers.Serializer):
    kind = serializers.CharField()
    text = serializers.CharField()
    users = AdminPersonSerializer(many=True)


class PlatformSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlatformSettings
        fields = ["registration_open", "announcement", "updated_at"]
        read_only_fields = ["updated_at"]


class PublicSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlatformSettings
        fields = ["registration_open", "announcement"]
        read_only_fields = fields
