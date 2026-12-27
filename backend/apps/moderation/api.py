import mimetypes

from django.core.exceptions import ObjectDoesNotExist
from django.db import transaction
from django.db.models import Count, ProtectedError, Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, OpenApiTypes, extend_schema
from rest_framework import generics, status, viewsets
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.serializers import PERSON_RELATED, person_related
from apps.core.exceptions import DomainError
from apps.core.http import validated
from apps.core.permissions import IsAnyAdmin, IsPlatformAdmin
from apps.core.throttles import ReportThrottle
from apps.institutions.models import Institution
from apps.institutions.serializers import AdminInstitutionSerializer
from apps.opportunities.models import Company, Opportunity
from apps.opportunities.serializers import CompanySerializer, OpportunitySerializer
from apps.portfolios.models import Achievement
from apps.portfolios.services import decide_achievement
from apps.profiles.models import VerificationRequest
from apps.profiles.services import decide_verification, verification_queue
from apps.skills.models import Skill

from . import serializers, services
from .models import AuditLog, PlatformSettings, Report


class PublicSettingsView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(responses=serializers.PublicSettingsSerializer)
    def get(self, request):
        return Response(serializers.PublicSettingsSerializer(PlatformSettings.load()).data)


class ReportCreateView(APIView):
    throttle_classes = [ReportThrottle]

    @extend_schema(request=serializers.ReportCreateSerializer, responses={201: None})
    def post(self, request):
        services.create_report(request.user, **validated(serializers.ReportCreateSerializer, request))
        return Response(status=status.HTTP_201_CREATED)


# --- Administration --------------------------------------------------------
class AdminAPIView(APIView):
    permission_classes = [IsPlatformAdmin]

    def handle_exception(self, exc):
        if isinstance(exc, ObjectDoesNotExist):
            exc = Http404()
        return super().handle_exception(exc)


@extend_schema(
    parameters=[
        OpenApiParameter("q", str),
        OpenApiParameter("role", str, enum=User.Role.values),
        OpenApiParameter("status", str, enum=["active", "suspended", "unverified"]),
    ]
)
class UserListView(generics.ListAPIView):
    permission_classes = [IsPlatformAdmin]
    serializer_class = serializers.AdminUserSerializer

    def get_queryset(self):
        params = self.request.query_params
        queryset = (
            User.objects.filter(deleted_at__isnull=True)
            .select_related(*PERSON_RELATED)
            .annotate(open_reports=Count("reports_received", filter=Q(reports_received__status="OPEN")))
            .order_by("-created_at")
        )
        if query := params.get("q", "").strip():
            queryset = queryset.filter(Q(full_name__icontains=query) | Q(email__icontains=query))
        if params.get("role") in User.Role.values:
            queryset = queryset.filter(role=params["role"])
        conditions = {
            "active": Q(is_active=True),
            "suspended": Q(is_active=False),
            "unverified": Q(email_verified_at__isnull=True),
        }
        if condition := conditions.get(params.get("status")):
            queryset = queryset.filter(condition)
        return queryset


class UserDetailView(AdminAPIView):
    @extend_schema(request=serializers.UserStatusSerializer, responses=serializers.AdminPersonSerializer)
    def patch(self, request, pk):
        """Suspend or restore an account."""
        user = get_object_or_404(User.objects.select_related(*PERSON_RELATED), pk=pk)
        data = validated(serializers.UserStatusSerializer, request)
        if data["is_active"]:
            services.restore_user(request.user, user)
        else:
            services.suspend_user(request.user, user, reason=data["reason"])
        return Response(serializers.AdminPersonSerializer(user).data)


@extend_schema(parameters=[OpenApiParameter("status", str, enum=Report.Status.values)])
class ReportListView(generics.ListAPIView):
    permission_classes = [IsPlatformAdmin]
    serializer_class = serializers.ReportSerializer

    def get_queryset(self):
        wanted = self.request.query_params.get("status", "OPEN")
        queryset = Report.objects.select_related(*person_related("reporter", "reported_user"))
        return queryset.filter(status=wanted) if wanted in Report.Status.values else queryset


class ReportResolveView(AdminAPIView):
    @extend_schema(request=serializers.ResolveSerializer, responses=serializers.ReportSerializer)
    def post(self, request, pk):
        report = services.resolve_report(
            request.user, pk, **validated(serializers.ResolveSerializer, request)
        )
        return Response(serializers.ReportSerializer(report).data)


@extend_schema(parameters=[OpenApiParameter("status", str, enum=["PENDING", "APPROVED", "REJECTED"])])
class VerificationListView(generics.ListAPIView):
    permission_classes = [IsAnyAdmin]
    queryset = VerificationRequest.objects.none()
    serializer_class = serializers.AdminVerificationSerializer

    def get_queryset(self):
        wanted = self.request.query_params.get("status", "PENDING")
        return (
            verification_queue(self.request.user)
            .filter(status=wanted)
            .select_related(*person_related("profile__user"))
        )


class VerificationDocumentView(AdminAPIView):
    permission_classes = [IsAnyAdmin]

    @extend_schema(responses={(200, "application/octet-stream"): OpenApiTypes.BINARY})
    def get(self, request, pk):
        item = verification_queue(request.user).get(pk=pk, status="PENDING")
        kind = mimetypes.guess_type(item.document.name)[0] or "application/octet-stream"
        response = FileResponse(item.document.open("rb"), content_type=kind)
        # Uploaded by a user: never let it run as part of this site.
        response["Content-Security-Policy"] = "sandbox; default-src 'none'; img-src 'self'"
        response["Cache-Control"] = "private, no-store"
        return response


class VerificationDecideView(AdminAPIView):
    permission_classes = [IsAnyAdmin]

    @extend_schema(request=serializers.DecisionSerializer, responses=serializers.AdminVerificationSerializer)
    def post(self, request, pk):
        item = decide_verification(request.user, pk, **validated(serializers.DecisionSerializer, request))
        return Response(serializers.AdminVerificationSerializer(item).data)


class AchievementListView(generics.ListAPIView):
    permission_classes = [IsPlatformAdmin]
    serializer_class = serializers.AdminAchievementSerializer

    def get_queryset(self):
        return (
            Achievement.objects.filter(status=Achievement.Status.PENDING)
            .select_related(*person_related("student__user"))
            .order_by("updated_at")
        )


class AchievementDecideView(AdminAPIView):
    @extend_schema(request=serializers.DecisionSerializer, responses=serializers.AdminAchievementSerializer)
    def post(self, request, pk):
        item = decide_achievement(request.user, pk, **validated(serializers.DecisionSerializer, request))
        return Response(serializers.AdminAchievementSerializer(item).data)


class SuspiciousView(AdminAPIView):
    @extend_schema(responses=serializers.SuspiciousSerializer(many=True))
    def get(self, request):
        return Response(serializers.SuspiciousSerializer(services.suspicious_activity(), many=True).data)


class AuditLogView(generics.ListAPIView):
    permission_classes = [IsPlatformAdmin]
    serializer_class = serializers.AuditLogSerializer
    queryset = AuditLog.objects.select_related("actor")


class PlatformSettingsView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsPlatformAdmin]
    serializer_class = serializers.PlatformSettingsSerializer
    http_method_names = ["get", "patch", "head", "options"]

    def get_object(self):
        return PlatformSettings.load()

    def perform_update(self, serializer):
        item = serializer.save()
        services.audit(self.request.user, "settings.updated", item, **serializer.validated_data)


class DirectoryViewSet(viewsets.ModelViewSet):
    """Create, edit and delete directory entries. Every change is written to the audit log."""

    permission_classes = [IsPlatformAdmin]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]
    search_field = "name"

    def get_queryset(self):
        queryset = super().get_queryset()
        if query := self.request.query_params.get("q", "").strip():
            queryset = queryset.filter(**{f"{self.search_field}__icontains": query})
        return queryset

    def _audit(self, action, instance):
        services.audit(self.request.user, f"{instance._meta.model_name}.{action}", instance)

    def perform_create(self, serializer):
        self._audit("created", serializer.save())

    def perform_update(self, serializer):
        self._audit("updated", serializer.save())

    def perform_destroy(self, instance):
        try:
            with transaction.atomic():  # A refused delete must not leave an audit entry.
                self._audit("deleted", instance)
                instance.delete()
        except ProtectedError as exc:
            raise DomainError("in_use", f"{instance} is in use. Deactivate it instead.") from exc


class InstitutionViewSet(DirectoryViewSet):
    queryset = (
        Institution.objects.prefetch_related("domains")
        .annotate(student_count=Count("students"))
        .order_by("name")
    )
    serializer_class = AdminInstitutionSerializer


class SkillViewSet(DirectoryViewSet):
    queryset = (
        Skill.objects.select_related("category")
        .annotate(
            student_count=Count("student_skills__student", distinct=True),
            question_count=Count("questions", distinct=True),
        )
        .order_by("name")
    )
    serializer_class = serializers.AdminSkillSerializer


class CompanyViewSet(DirectoryViewSet):
    queryset = Company.objects.order_by("name")
    serializer_class = CompanySerializer


class OpportunityViewSet(DirectoryViewSet):
    queryset = (
        Opportunity.objects.select_related("company").prefetch_related("skills").order_by("-created_at")
    )
    serializer_class = OpportunitySerializer
    search_field = "title"
