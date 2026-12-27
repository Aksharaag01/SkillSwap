from rest_framework import serializers

from apps.discovery.serializers import ScoreSerializer
from apps.opportunities.serializers import OpportunitySerializer
from apps.projects.serializers import ProjectCardSerializer


class OpportunityMatchSerializer(serializers.Serializer):
    type = serializers.ChoiceField(choices=["project", "opportunity"])
    match = ScoreSerializer()
    project = ProjectCardSerializer(allow_null=True)
    opportunity = OpportunitySerializer(allow_null=True)
