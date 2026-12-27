from rest_framework import serializers

from apps.skills.models import Skill
from apps.skills.serializers import SkillRefSerializer

from .models import Company, Opportunity


class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = ["id", "name", "website", "description"]


class OpportunitySerializer(serializers.ModelSerializer):
    company = CompanySerializer(read_only=True)
    company_id = serializers.PrimaryKeyRelatedField(
        source="company", queryset=Company.objects.all(), write_only=True
    )
    skills = SkillRefSerializer(many=True, read_only=True)
    skill_ids = serializers.PrimaryKeyRelatedField(
        source="skills", queryset=Skill.objects.all(), many=True, write_only=True, allow_empty=False
    )

    class Meta:
        model = Opportunity
        fields = [
            "id",
            "company",
            "company_id",
            "title",
            "description",
            "kind",
            "mode",
            "location",
            "skills",
            "skill_ids",
            "apply_url",
            "closes_on",
            "is_published",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]
