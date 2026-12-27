from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from . import services
from .models import Skill, SkillCategory, StudentSkill, TrustLabel


class SkillCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = SkillCategory
        fields = ["id", "name"]


class SkillSerializer(serializers.ModelSerializer):
    category = serializers.CharField(source="category.name", read_only=True)

    class Meta:
        model = Skill
        fields = ["id", "name", "category"]


class SkillRefSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ["id", "name"]


class StudentSkillSerializer(serializers.ModelSerializer):
    """Needs StudentSkill.objects.with_trust()."""

    skill = SkillSerializer(read_only=True)
    labels = serializers.SerializerMethodField()
    endorsement_count = serializers.IntegerField(read_only=True)
    evidence_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = StudentSkill
        fields = [
            "id",
            "skill",
            "kind",
            "proficiency",
            "description",
            "evidence_url",
            "labels",
            "endorsement_count",
            "evidence_count",
        ]
        read_only_fields = fields

    @extend_schema_field(serializers.ListField(child=serializers.ChoiceField(choices=TrustLabel.choices)))
    def get_labels(self, obj):
        return obj.labels


class MySkillSerializer(StudentSkillSerializer):
    can_assess = serializers.SerializerMethodField()

    class Meta(StudentSkillSerializer.Meta):
        fields = [*StudentSkillSerializer.Meta.fields, "can_assess"]
        read_only_fields = fields

    def get_can_assess(self, obj) -> bool:
        return (
            obj.kind == StudentSkill.Kind.OFFERED
            and not obj.assessment_passed
            and obj.skill_id in self.context["assessable"]
        )


class StudentSkillCreateSerializer(serializers.ModelSerializer):
    skill_id = serializers.PrimaryKeyRelatedField(
        source="skill", queryset=Skill.objects.filter(is_active=True)
    )

    class Meta:
        model = StudentSkill
        fields = ["skill_id", "kind", "proficiency", "description", "evidence_url"]

    def create(self, validated_data):
        return services.add_skill(**validated_data)


class StudentSkillUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentSkill
        fields = ["proficiency", "description", "evidence_url"]

    def update(self, instance, validated_data):
        return services.update_skill(instance, **validated_data)


class QuestionSerializer(serializers.Serializer):
    """The correct option is never sent to the browser."""

    id = serializers.UUIDField()
    prompt = serializers.CharField()
    options = serializers.ListField(child=serializers.CharField())


class AssessmentSerializer(serializers.Serializer):
    skill = SkillRefSerializer()
    expires_at = serializers.DateTimeField()
    pass_percent = serializers.IntegerField()
    questions = QuestionSerializer(many=True)


class AssessmentSubmitSerializer(serializers.Serializer):
    answers = serializers.DictField(child=serializers.IntegerField(min_value=0, max_value=5))


class AssessmentResultSerializer(serializers.Serializer):
    score = serializers.IntegerField()
    passed = serializers.BooleanField()
    pass_percent = serializers.IntegerField()
