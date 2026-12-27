from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.accounts.models import User
from apps.accounts.serializers import PersonSerializer
from apps.skills.models import Proficiency, Skill
from apps.skills.serializers import SkillRefSerializer

from .models import Contribution, Project, ProjectInvitation, ProjectMember, ProjectMilestone, ProjectSkill


class ProjectSkillSerializer(serializers.ModelSerializer):
    skill = SkillRefSerializer(read_only=True)

    class Meta:
        model = ProjectSkill
        fields = ["skill", "min_proficiency"]


class ProjectSkillInputSerializer(serializers.Serializer):
    skill_id = serializers.PrimaryKeyRelatedField(source="skill", queryset=Skill.objects.all())
    min_proficiency = serializers.ChoiceField(choices=Proficiency.choices, default=Proficiency.INTERMEDIATE)


class ProjectCardSerializer(serializers.ModelSerializer):
    """Load rows with services.with_card_data()."""

    lead = PersonSerializer(read_only=True)
    required_skills = ProjectSkillSerializer(many=True, read_only=True)
    member_count = serializers.SerializerMethodField()
    milestone_count = serializers.IntegerField(read_only=True)
    milestones_done = serializers.IntegerField(read_only=True)

    class Meta:
        model = Project
        fields = [
            "id",
            "title",
            "description",
            "category",
            "status",
            "team_size",
            "member_count",
            "deadline",
            "lead",
            "required_skills",
            "milestone_count",
            "milestones_done",
            "created_at",
        ]
        read_only_fields = fields

    def get_member_count(self, project) -> int:
        return len(project.members.all())


class ProjectMemberSerializer(serializers.ModelSerializer):
    user = PersonSerializer(read_only=True)
    is_lead = serializers.SerializerMethodField()

    class Meta:
        model = ProjectMember
        fields = ["id", "user", "role", "is_lead", "created_at"]
        read_only_fields = fields

    def get_is_lead(self, member) -> bool:
        return member.user_id == member.project.lead_id


class InvitationSerializer(serializers.ModelSerializer):
    user = PersonSerializer(read_only=True)
    project = serializers.SerializerMethodField()

    class Meta:
        model = ProjectInvitation
        fields = ["id", "project", "user", "kind", "status", "role", "message", "created_at", "responded_at"]
        read_only_fields = fields

    @extend_schema_field(
        {"type": "object", "properties": {"id": {"type": "string"}, "title": {"type": "string"}}}
    )
    def get_project(self, item):
        return {"id": str(item.project_id), "title": item.project.title}


class ProjectDetailSerializer(ProjectCardSerializer):
    """Pass context["user"] and context["missing"]."""

    members = ProjectMemberSerializer(many=True, read_only=True)
    missing_skill_ids = serializers.SerializerMethodField()
    is_member = serializers.SerializerMethodField()
    is_lead = serializers.SerializerMethodField()
    is_hidden = serializers.SerializerMethodField()
    my_invitation = serializers.SerializerMethodField()

    class Meta(ProjectCardSerializer.Meta):
        fields = [
            *ProjectCardSerializer.Meta.fields,
            "repository_url",
            "demo_url",
            "completed_at",
            "members",
            "missing_skill_ids",
            "is_member",
            "is_lead",
            "is_hidden",
            "my_invitation",
        ]
        read_only_fields = fields

    @property
    def me(self):
        return self.context["user"]

    def get_missing_skill_ids(self, project) -> list[str]:
        return [str(pk) for pk in self.context["missing"]]

    def get_is_member(self, project) -> bool:
        return any(m.user_id == self.me.pk for m in project.members.all())

    def get_is_lead(self, project) -> bool:
        return project.lead_id == self.me.pk

    def get_is_hidden(self, project) -> bool:
        return bool(project.hidden_at)

    @extend_schema_field(InvitationSerializer(allow_null=True))
    def get_my_invitation(self, project):
        item = project.invitations.filter(user=self.me, status="PENDING").select_related("project").first()
        return InvitationSerializer(item).data if item else None


class ProjectWriteSerializer(serializers.ModelSerializer):
    skills = ProjectSkillInputSerializer(many=True, max_length=12)

    class Meta:
        model = Project
        fields = [
            "title",
            "description",
            "category",
            "team_size",
            "deadline",
            "repository_url",
            "demo_url",
            "skills",
        ]


class ProjectStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Project.Status.choices)


class JoinSerializer(serializers.Serializer):
    message = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")
    role = serializers.CharField(max_length=80, required=False, allow_blank=True, default="")


class InviteSerializer(JoinSerializer):
    user_id = serializers.PrimaryKeyRelatedField(
        source="invitee", queryset=User.objects.filter(is_active=True, role=User.Role.STUDENT)
    )


class MemberUpdateSerializer(serializers.Serializer):
    role = serializers.CharField(max_length=80, required=False)
    make_lead = serializers.BooleanField(required=False, default=False)


class MilestoneSerializer(serializers.ModelSerializer):
    assignee = PersonSerializer(read_only=True)
    assignee_id = serializers.PrimaryKeyRelatedField(
        source="assignee", queryset=User.objects.all(), write_only=True, required=False, allow_null=True
    )

    class Meta:
        model = ProjectMilestone
        fields = [
            "id",
            "title",
            "description",
            "assignee",
            "assignee_id",
            "due_date",
            "status",
            "completed_at",
        ]
        read_only_fields = ["id", "completed_at"]


class ContributionSerializer(serializers.ModelSerializer):
    author = PersonSerializer(read_only=True)
    confirmed_by = PersonSerializer(read_only=True)
    skills = SkillRefSerializer(many=True, read_only=True)
    skill_ids = serializers.PrimaryKeyRelatedField(
        source="skills", queryset=Skill.objects.all(), many=True, write_only=True, required=False
    )

    class Meta:
        model = Contribution
        fields = [
            "id",
            "author",
            "title",
            "description",
            "url",
            "skills",
            "skill_ids",
            "confirmed_by",
            "confirmed_at",
            "created_at",
        ]
        read_only_fields = ["id", "confirmed_at", "created_at"]
