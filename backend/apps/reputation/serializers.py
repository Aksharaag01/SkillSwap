from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.accounts.models import User
from apps.accounts.serializers import PersonSerializer
from apps.collaboration.models import LearningSession
from apps.projects.models import Project
from apps.skills.models import Skill
from apps.skills.serializers import SkillRefSerializer

from .models import Review


class ReviewSerializer(serializers.ModelSerializer):
    reviewer = PersonSerializer(read_only=True)
    average = serializers.FloatField(read_only=True)
    context = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = [
            "id",
            "reviewer",
            "reliability",
            "communication",
            "skill_quality",
            "average",
            "comment",
            "context",
            "created_at",
        ]
        read_only_fields = fields

    @extend_schema_field(serializers.CharField())
    def get_context(self, review):
        return review.project.title if review.project_id else f"Session on {review.session.skill.name}"


class ReviewCreateSerializer(serializers.ModelSerializer):
    reviewee_id = serializers.PrimaryKeyRelatedField(source="reviewee", queryset=User.objects.all())
    session_id = serializers.PrimaryKeyRelatedField(
        source="session", queryset=LearningSession.objects.all(), required=False, allow_null=True
    )
    project_id = serializers.PrimaryKeyRelatedField(
        source="project", queryset=Project.objects.all(), required=False, allow_null=True
    )
    endorsed_skill_ids = serializers.PrimaryKeyRelatedField(
        source="endorsed_skills", queryset=Skill.objects.all(), many=True, required=False
    )

    class Meta:
        model = Review
        fields = [
            "reviewee_id",
            "session_id",
            "project_id",
            "reliability",
            "communication",
            "skill_quality",
            "comment",
            "endorsed_skill_ids",
        ]


class PendingReviewSerializer(serializers.Serializer):
    person = PersonSerializer()
    session_id = serializers.UUIDField(allow_null=True)
    project_id = serializers.UUIDField(allow_null=True)
    title = serializers.CharField()
    completed_at = serializers.DateTimeField()
    skills = serializers.SerializerMethodField()

    @extend_schema_field(SkillRefSerializer(many=True))
    def get_skills(self, item):
        return SkillRefSerializer([s.skill for s in item["skills"]], many=True).data


class ReputationComponentSerializer(serializers.Serializer):
    key = serializers.CharField()
    label = serializers.CharField()
    points = serializers.FloatField()
    max_points = serializers.IntegerField()
    count = serializers.IntegerField()
    explanation = serializers.CharField()


class ReputationSerializer(serializers.Serializer):
    score = serializers.FloatField()
    components = ReputationComponentSerializer(many=True)
