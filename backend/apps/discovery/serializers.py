from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.accounts.serializers import PersonSerializer
from apps.profiles.models import StudentProfile
from apps.profiles.serializers import InterestSerializer
from apps.skills.serializers import StudentSkillSerializer


class ScoreSerializer(serializers.Serializer):
    total = serializers.FloatField()
    skill = serializers.FloatField()
    goal = serializers.FloatField()
    availability = serializers.FloatField()
    preference = serializers.FloatField()
    is_reciprocal = serializers.BooleanField()
    reasons = serializers.ListField(child=serializers.DictField(child=serializers.CharField()))


def score_from_match(match) -> dict:
    return {
        "total": float(match.score),
        "skill": float(match.skill_score),
        "goal": float(match.goal_score),
        "availability": float(match.availability_score),
        "preference": float(match.preference_score),
        "is_reciprocal": match.is_reciprocal,
        "reasons": match.reasons,
    }


def score_from_result(result) -> dict:
    return {
        "total": result.score,
        "is_reciprocal": result.reciprocal,
        "reasons": result.reasons,
        **{
            name: round(getattr(result, name).score, 1)
            for name in ("skill", "goal", "availability", "preference")
        },
    }


class StudentCardSerializer(serializers.ModelSerializer):
    """What one student may see about another. Load rows with services.for_cards().

    Pass context["scores"], a map of profile id to score, to show compatibility.
    """

    user = PersonSerializer(read_only=True)
    skills_offered = serializers.SerializerMethodField()
    skills_wanted = serializers.SerializerMethodField()
    college_verified = serializers.SerializerMethodField()
    has_portfolio = serializers.SerializerMethodField()
    match = serializers.SerializerMethodField()

    class Meta:
        model = StudentProfile
        fields = [
            "id",
            "handle",
            "user",
            "academic_year",
            "bio",
            "skills_offered",
            "skills_wanted",
            "college_verified",
            "has_portfolio",
            "reputation_score",
            "match",
        ]
        read_only_fields = fields
        extra_kwargs = {"reputation_score": {"coerce_to_string": False}}

    def _skills(self, profile, kind):
        return StudentSkillSerializer([s for s in profile.skills.all() if s.kind == kind], many=True).data

    @extend_schema_field(StudentSkillSerializer(many=True))
    def get_skills_offered(self, profile):
        return self._skills(profile, "OFFERED")

    @extend_schema_field(StudentSkillSerializer(many=True))
    def get_skills_wanted(self, profile):
        return self._skills(profile, "WANTED")

    def get_college_verified(self, profile) -> bool:
        return bool(profile.college_verified_at)

    def get_has_portfolio(self, profile) -> bool:
        return profile.portfolio.visibility != "PRIVATE"

    @extend_schema_field(ScoreSerializer(allow_null=True))
    def get_match(self, profile):
        return self.context.get("scores", {}).get(profile.pk)


class RelationshipSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=["NONE", "SENT", "RECEIVED", "CONNECTED"])
    request_id = serializers.UUIDField(allow_null=True)
    can_message = serializers.BooleanField()


class StudentDetailSerializer(StudentCardSerializer):
    interests = InterestSerializer(many=True, read_only=True)
    relationship = serializers.SerializerMethodField()

    class Meta(StudentCardSerializer.Meta):
        fields = [
            *StudentCardSerializer.Meta.fields,
            "interests",
            "goals",
            "collaboration_mode",
            "commitment",
            "github_url",
            "linkedin_url",
            "website_url",
            "relationship",
        ]
        read_only_fields = fields

    @extend_schema_field(RelationshipSerializer)
    def get_relationship(self, profile):
        return self.context["relationship"]


class SectionsSerializer(serializers.Serializer):
    recommended = StudentCardSerializer(many=True)
    partners = StudentCardSerializer(many=True)
    experts = StudentCardSerializer(many=True)
    teammates = StudentCardSerializer(many=True)
    recently_active = StudentCardSerializer(many=True)
