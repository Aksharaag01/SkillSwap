from django.core.exceptions import ObjectDoesNotExist
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.serializers import person_related
from apps.core.http import validated
from apps.core.permissions import IsVerifiedStudent
from apps.core.throttles import OutreachThrottle
from apps.discovery.filters import parse_uuid
from apps.discovery.serializers import StudentCardSerializer, score_from_result
from apps.discovery.services import for_cards
from apps.matching.services import missing_skills, team_suggestions
from apps.profiles.models import StudentProfile

from . import serializers, services
from .models import Project, ProjectInvitation, ProjectMember


class ProjectBaseView(APIView):
    """Missing rows become a 404, also when a service raises DoesNotExist."""

    permission_classes = [IsVerifiedStudent]

    def handle_exception(self, exc):
        if isinstance(exc, ObjectDoesNotExist):
            exc = Http404()
        return super().handle_exception(exc)

    def visible(self, pk) -> Project:
        return get_object_or_404(services.visible_projects(self.request.user), pk=pk)

    def as_member(self, pk) -> Project:
        project = self.visible(pk)
        services.check_member(self.request.user, project)
        return project

    def detail(self, pk):
        project = get_object_or_404(
            services.with_card_data(services.visible_projects(self.request.user)).prefetch_related(
                "members__project", *[f"members__{path}" for path in person_related("user")]
            ),
            pk=pk,
        )
        context = {"user": self.request.user, "missing": missing_skills(project)}
        return serializers.ProjectDetailSerializer(project, context=context).data


@extend_schema(
    parameters=[
        OpenApiParameter("q", str),
        OpenApiParameter("skill", str, description="Skill id"),
        OpenApiParameter("category", str, enum=Project.Category.values),
        OpenApiParameter("status", str, enum=Project.Status.values),
        OpenApiParameter("mine", str, enum=["true"], description="Only projects I belong to"),
    ]
)
class ProjectListView(generics.ListAPIView):
    permission_classes = [IsVerifiedStudent]
    queryset = Project.objects.none()
    serializer_class = serializers.ProjectCardSerializer

    def get_queryset(self):
        user, params = self.request.user, self.request.query_params
        queryset = services.visible_projects(user)
        if params.get("mine") == "true":
            queryset = queryset.filter(pk__in=ProjectMember.objects.filter(user=user).values("project"))
        else:
            queryset = queryset.filter(hidden_at__isnull=True).exclude(status=Project.Status.ARCHIVED)
        if query := params.get("q", "").strip():
            queryset = queryset.filter(Q(title__icontains=query) | Q(description__icontains=query))
        if skill := params.get("skill"):
            queryset = queryset.filter(required_skills__skill=parse_uuid(skill))
        if (category := params.get("category")) in Project.Category.values:
            queryset = queryset.filter(category=category)
        if (wanted := params.get("status")) in Project.Status.values:
            queryset = queryset.filter(status=wanted)
        return services.with_card_data(queryset).order_by("-created_at")

    @extend_schema(
        request=serializers.ProjectWriteSerializer, responses={201: serializers.ProjectCardSerializer}
    )
    def post(self, request):
        project = services.create_project(
            request.user, **validated(serializers.ProjectWriteSerializer, request)
        )
        card = services.for_project_cards([project.pk]).get()
        return Response(self.serializer_class(card).data, status=status.HTTP_201_CREATED)


class ProjectDetailView(ProjectBaseView):
    @extend_schema(responses=serializers.ProjectDetailSerializer)
    def get(self, request, pk):
        return Response(self.detail(pk))

    @extend_schema(request=serializers.ProjectWriteSerializer, responses=serializers.ProjectDetailSerializer)
    def patch(self, request, pk):
        self.visible(pk)
        data = validated(serializers.ProjectWriteSerializer, request, partial=True)
        services.update_project(request.user, pk, **data)
        return Response(self.detail(pk))

    @extend_schema(responses={204: None})
    def delete(self, request, pk):
        self.visible(pk)
        services.delete_project(request.user, pk)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ProjectStatusView(ProjectBaseView):
    @extend_schema(request=serializers.ProjectStatusSerializer, responses=serializers.ProjectDetailSerializer)
    def post(self, request, pk):
        self.visible(pk)
        services.change_status(request.user, pk, **validated(serializers.ProjectStatusSerializer, request))
        return Response(self.detail(pk))


class JoinView(ProjectBaseView):
    throttle_classes = [OutreachThrottle]

    @extend_schema(request=serializers.JoinSerializer, responses={201: serializers.InvitationSerializer})
    def post(self, request, pk):
        self.visible(pk)
        item = services.request_to_join(request.user, pk, **validated(serializers.JoinSerializer, request))
        return Response(serializers.InvitationSerializer(item).data, status=status.HTTP_201_CREATED)


class InviteView(ProjectBaseView):
    throttle_classes = [OutreachThrottle]

    @extend_schema(request=serializers.InviteSerializer, responses={201: serializers.InvitationSerializer})
    def post(self, request, pk):
        self.visible(pk)
        item = services.invite(request.user, pk, **validated(serializers.InviteSerializer, request))
        return Response(serializers.InvitationSerializer(item).data, status=status.HTTP_201_CREATED)


class LeaveView(ProjectBaseView):
    @extend_schema(request=None, responses={204: None})
    def post(self, request, pk):
        self.visible(pk)
        services.leave_project(request.user, pk)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ProjectInvitationsView(ProjectBaseView):
    """Pending invitations and join requests of one project, for its lead."""

    @extend_schema(responses=serializers.InvitationSerializer(many=True))
    def get(self, request, pk):
        project = self.visible(pk)
        services.check_lead(request.user, project)
        items = project.invitations.filter(status="PENDING").select_related(
            "project", *person_related("user")
        )
        return Response(serializers.InvitationSerializer(items, many=True).data)


class SuggestionsView(ProjectBaseView):
    """Up to 12 students who offer a skill the team is missing."""

    @extend_schema(responses=StudentCardSerializer(many=True))
    def get(self, request, pk):
        project = get_object_or_404(
            services.visible_projects(request.user)
            .select_related("lead")
            .prefetch_related("required_skills"),
            pk=pk,
        )
        services.check_lead(request.user, project)
        ranked = team_suggestions(project)[:12]
        cards = {p.pk: p for p in for_cards(StudentProfile.objects.filter(pk__in=[p.pk for p, _ in ranked]))}
        context = {"scores": {p.pk: score_from_result(result) for p, result in ranked}}
        return Response(
            StudentCardSerializer([cards[p.pk] for p, _ in ranked], many=True, context=context).data
        )


class MemberView(ProjectBaseView):
    @extend_schema(request=serializers.MemberUpdateSerializer, responses=serializers.ProjectDetailSerializer)
    def patch(self, request, pk, member_id):
        self.as_member(pk)
        services.update_member(
            request.user, pk, member_id, **validated(serializers.MemberUpdateSerializer, request)
        )
        return Response(self.detail(pk))

    @extend_schema(responses={204: None})
    def delete(self, request, pk, member_id):
        self.as_member(pk)
        services.remove_member(request.user, pk, member_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MilestoneListView(ProjectBaseView):
    @extend_schema(responses=serializers.MilestoneSerializer(many=True))
    def get(self, request, pk):
        items = self.as_member(pk).milestones.select_related(*person_related("assignee"))
        return Response(serializers.MilestoneSerializer(items, many=True).data)

    @extend_schema(request=serializers.MilestoneSerializer, responses={201: serializers.MilestoneSerializer})
    def post(self, request, pk):
        self.as_member(pk)
        item = services.save_milestone(
            request.user, pk, **validated(serializers.MilestoneSerializer, request)
        )
        return Response(serializers.MilestoneSerializer(item).data, status=status.HTTP_201_CREATED)


class MilestoneDetailView(ProjectBaseView):
    @extend_schema(request=serializers.MilestoneSerializer, responses=serializers.MilestoneSerializer)
    def patch(self, request, pk, milestone_id):
        self.as_member(pk)
        data = validated(serializers.MilestoneSerializer, request, partial=True)
        item = services.save_milestone(request.user, pk, milestone_id, **data)
        return Response(serializers.MilestoneSerializer(item).data)

    @extend_schema(responses={204: None})
    def delete(self, request, pk, milestone_id):
        self.as_member(pk)
        services.delete_milestone(request.user, pk, milestone_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ContributionListView(ProjectBaseView):
    @extend_schema(responses=serializers.ContributionSerializer(many=True))
    def get(self, request, pk):
        items = (
            self.as_member(pk)
            .contributions.select_related(*person_related("author", "confirmed_by"))
            .prefetch_related("skills")
        )
        return Response(serializers.ContributionSerializer(items, many=True).data)

    @extend_schema(
        request=serializers.ContributionSerializer, responses={201: serializers.ContributionSerializer}
    )
    def post(self, request, pk):
        self.as_member(pk)
        item = services.add_contribution(
            request.user, pk, **validated(serializers.ContributionSerializer, request)
        )
        return Response(serializers.ContributionSerializer(item).data, status=status.HTTP_201_CREATED)


class ContributionDetailView(ProjectBaseView):
    @extend_schema(responses={204: None})
    def delete(self, request, pk, contribution_id):
        self.as_member(pk)
        services.delete_contribution(request.user, pk, contribution_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ContributionConfirmView(ProjectBaseView):
    @extend_schema(request=None, responses=serializers.ContributionSerializer)
    def post(self, request, pk, contribution_id):
        self.as_member(pk)
        item = services.confirm_contribution(request.user, pk, contribution_id)
        return Response(serializers.ContributionSerializer(item).data)


@extend_schema(parameters=[OpenApiParameter("status", str, enum=["PENDING", "HISTORY"])])
class MyInvitationsView(generics.ListAPIView):
    """Invitations sent to me, my requests to join, and requests to join projects I lead."""

    permission_classes = [IsVerifiedStudent]
    queryset = ProjectInvitation.objects.none()
    serializer_class = serializers.InvitationSerializer

    def get_queryset(self):
        user = self.request.user
        queryset = ProjectInvitation.objects.filter(
            Q(user=user) | Q(project__lead=user, kind=ProjectInvitation.Kind.JOIN_REQUEST)
        ).select_related("project", *person_related("user"))
        if self.request.query_params.get("status") == "HISTORY":
            return queryset.exclude(status="PENDING")
        return queryset.filter(status="PENDING")


class InvitationActionView(ProjectBaseView):
    """`verb` is set in urls.py: accept, reject or cancel."""

    verb = None

    @extend_schema(request=None, responses=serializers.InvitationSerializer)
    def post(self, request, pk):
        item = services.respond_to_invitation(request.user, pk, self.verb)
        return Response(serializers.InvitationSerializer(item).data)
