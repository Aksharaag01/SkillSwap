from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.accounts.serializers import PersonSerializer
from apps.reputation.serializers import ReputationSerializer, ReviewSerializer
from apps.skills.serializers import SkillRefSerializer, StudentSkillSerializer

from .models import Achievement, Portfolio, PortfolioRepository


class PortfolioSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = Portfolio
        fields = ["headline", "visibility", "show_feedback", "show_sessions", "show_reputation"]


class RepositorySerializer(serializers.ModelSerializer):
    class Meta:
        model = PortfolioRepository
        fields = ["id", "name", "url", "description"]
        read_only_fields = ["id"]


class AchievementSerializer(serializers.ModelSerializer):
    class Meta:
        model = Achievement
        fields = ["id", "title", "issuer", "achieved_on", "proof_url", "status", "decision_note"]
        read_only_fields = ["id", "status", "decision_note"]


class PublicAchievementSerializer(AchievementSerializer):
    """Outsiders see verified or self-reported. A review in progress is private."""

    status = serializers.SerializerMethodField()

    class Meta(AchievementSerializer.Meta):
        fields = ["id", "title", "issuer", "achieved_on", "proof_url", "status"]

    def get_status(self, item) -> str:
        return "VERIFIED" if item.status == Achievement.Status.VERIFIED else "SELF_REPORTED"


class PortfolioProjectSerializer(serializers.Serializer):
    """Built from a ProjectMember row."""

    id = serializers.UUIDField(source="project.id")
    title = serializers.CharField(source="project.title")
    description = serializers.CharField(source="project.description")
    category = serializers.CharField(source="project.category")
    completed_at = serializers.DateTimeField(source="project.completed_at")
    repository_url = serializers.CharField(source="project.repository_url")
    demo_url = serializers.CharField(source="project.demo_url")
    role = serializers.CharField()
    team_count = serializers.SerializerMethodField()
    skills = serializers.SerializerMethodField()

    def get_team_count(self, member) -> int:
        return len(member.project.members.all())

    @extend_schema_field(SkillRefSerializer(many=True))
    def get_skills(self, member):
        return SkillRefSerializer([ps.skill for ps in member.project.required_skills.all()], many=True).data


class PortfolioContributionSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    title = serializers.CharField()
    description = serializers.CharField()
    url = serializers.CharField()
    project = serializers.CharField(source="project.title")
    skills = SkillRefSerializer(many=True)
    confirmed_by = PersonSerializer(allow_null=True)
    confirmed_at = serializers.DateTimeField()


class PortfolioSessionSerializer(serializers.Serializer):
    """The partner is not named. They did not agree to appear on this page."""

    id = serializers.UUIDField()
    skill = serializers.CharField(source="skill.name")
    completed_at = serializers.DateTimeField()
    taught = serializers.SerializerMethodField()

    def get_taught(self, session) -> bool:
        return session.teacher_id in (None, self.context["owner_id"])


class PortfolioSerializer(serializers.Serializer):
    handle = serializers.CharField(source="student.handle")
    person = PersonSerializer(source="student.user")
    academic_year = serializers.IntegerField(source="student.academic_year")
    college_verified = serializers.SerializerMethodField()
    bio = serializers.CharField(source="student.bio")
    github_url = serializers.CharField(source="student.github_url")
    linkedin_url = serializers.CharField(source="student.linkedin_url")
    website_url = serializers.CharField(source="student.website_url")
    settings = PortfolioSettingsSerializer(source="portfolio")
    is_owner = serializers.SerializerMethodField()
    skills = StudentSkillSerializer(many=True)
    projects = PortfolioProjectSerializer(many=True)
    contributions = PortfolioContributionSerializer(many=True)
    repositories = RepositorySerializer(many=True)
    achievements = PublicAchievementSerializer(many=True)
    sessions = PortfolioSessionSerializer(many=True)
    session_count = serializers.IntegerField(allow_null=True)
    reviews = ReviewSerializer(many=True)
    reputation = ReputationSerializer(allow_null=True)

    def get_college_verified(self, data) -> bool:
        return bool(data["student"].college_verified_at)

    def get_is_owner(self, data) -> bool:
        return data["student"].user_id == self.context["viewer_id"]
