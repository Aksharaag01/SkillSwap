from rest_framework import serializers

from apps.accounts.models import User
from apps.accounts.serializers import PersonSerializer
from apps.skills.models import Skill
from apps.skills.serializers import SkillRefSerializer

from .models import CollaborationRequest, LearningSession


class RequestSerializer(serializers.ModelSerializer):
    sender = PersonSerializer(read_only=True)
    recipient = PersonSerializer(read_only=True)
    skill = SkillRefSerializer(read_only=True)
    offered_skill = SkillRefSerializer(read_only=True)

    class Meta:
        model = CollaborationRequest
        fields = [
            "id",
            "sender",
            "recipient",
            "kind",
            "skill",
            "offered_skill",
            "message",
            "status",
            "created_at",
            "responded_at",
        ]
        read_only_fields = fields


class RequestCreateSerializer(serializers.Serializer):
    recipient_id = serializers.PrimaryKeyRelatedField(
        source="recipient", queryset=User.objects.filter(is_active=True, role=User.Role.STUDENT)
    )
    kind = serializers.ChoiceField(choices=CollaborationRequest.Kind.choices)
    skill_id = serializers.PrimaryKeyRelatedField(
        source="skill", queryset=Skill.objects.all(), required=False, allow_null=True
    )
    offered_skill_id = serializers.PrimaryKeyRelatedField(
        source="offered_skill", queryset=Skill.objects.all(), required=False, allow_null=True
    )
    message = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")


class SessionSerializer(serializers.ModelSerializer):
    """Pass context["user"]. Several fields are written from that person's point of view."""

    organizer = PersonSerializer(read_only=True)
    partner = PersonSerializer(read_only=True)
    skill = SkillRefSerializer(read_only=True)
    teaching = serializers.SerializerMethodField()
    needs_my_response = serializers.SerializerMethodField()
    confirmed_by_me = serializers.SerializerMethodField()
    confirmed_by_other = serializers.SerializerMethodField()

    class Meta:
        model = LearningSession
        fields = [
            "id",
            "organizer",
            "partner",
            "skill",
            "topic",
            "agenda",
            "starts_at",
            "ends_at",
            "mode",
            "meeting_url",
            "location",
            "status",
            "completed_at",
            "teaching",
            "needs_my_response",
            "confirmed_by_me",
            "confirmed_by_other",
        ]
        read_only_fields = fields

    @property
    def me(self):
        return self.context["user"]

    def get_teaching(self, session) -> str:
        if session.teacher_id is None:
            return "BOTH"
        return "ME" if session.teacher_id == self.me.pk else "THEM"

    def get_needs_my_response(self, session) -> bool:
        return session.awaiting_response_from_id == self.me.pk

    def _confirmed(self, session, mine):
        is_organizer = session.organizer_id == self.me.pk
        return bool(session.organizer_confirmed_at if is_organizer == mine else session.partner_confirmed_at)

    def get_confirmed_by_me(self, session) -> bool:
        return self._confirmed(session, True)

    def get_confirmed_by_other(self, session) -> bool:
        return self._confirmed(session, False)


class SessionCreateSerializer(serializers.ModelSerializer):
    partner_id = serializers.PrimaryKeyRelatedField(
        source="partner", queryset=User.objects.filter(is_active=True, role=User.Role.STUDENT)
    )
    skill_id = serializers.PrimaryKeyRelatedField(source="skill", queryset=Skill.objects.all())
    teaching = serializers.ChoiceField(choices=["ME", "THEM", "BOTH"], default="THEM")

    class Meta:
        model = LearningSession
        fields = [
            "partner_id",
            "skill_id",
            "teaching",
            "topic",
            "agenda",
            "starts_at",
            "ends_at",
            "mode",
            "meeting_url",
            "location",
        ]


class RescheduleSerializer(serializers.Serializer):
    starts_at = serializers.DateTimeField()
    ends_at = serializers.DateTimeField()
