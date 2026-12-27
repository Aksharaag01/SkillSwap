from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.http import validated
from apps.core.permissions import IsStudent, IsVerifiedStudent
from apps.core.throttles import AssessmentThrottle

from . import serializers, services
from .models import Skill, SkillCategory, StudentSkill


class SkillCategoryListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = serializers.SkillCategorySerializer
    queryset = SkillCategory.objects.all()
    pagination_class = None


@extend_schema(parameters=[OpenApiParameter("q", str), OpenApiParameter("category", str)])
class SkillListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = serializers.SkillSerializer

    def get_queryset(self):
        queryset = Skill.objects.filter(is_active=True).select_related("category")
        if query := self.request.query_params.get("q", "").strip():
            queryset = queryset.filter(name__icontains=query)
        if category := self.request.query_params.get("category"):
            queryset = queryset.filter(category__name=category)
        return queryset


class MySkillsView(APIView):
    permission_classes = [IsStudent]

    def output(self, **filters):
        queryset = (
            StudentSkill.objects.with_trust()
            .filter(student=self.request.user.profile, **filters)
            .select_related("skill__category")
        )
        context = {"assessable": services.assessable_skill_ids()}
        return serializers.MySkillSerializer(queryset, many=True, context=context).data

    @extend_schema(responses=serializers.MySkillSerializer(many=True))
    def get(self, request):
        return Response(self.output())

    @extend_schema(
        request=serializers.StudentSkillCreateSerializer, responses={201: serializers.MySkillSerializer}
    )
    def post(self, request):
        serializer = serializers.StudentSkillCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        item = serializer.save(profile=request.user.profile)
        return Response(self.output(pk=item.pk)[0], status=status.HTTP_201_CREATED)


class MySkillDetailView(MySkillsView):
    http_method_names = ["patch", "delete", "options"]

    def get_object(self, request, pk):
        return get_object_or_404(
            StudentSkill.objects.select_related("student", "skill"), pk=pk, student=request.user.profile
        )

    @extend_schema(request=serializers.StudentSkillUpdateSerializer, responses=serializers.MySkillSerializer)
    def patch(self, request, pk):
        serializer = serializers.StudentSkillUpdateSerializer(
            self.get_object(request, pk), data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(self.output(pk=pk)[0])

    @extend_schema(responses={204: None})
    def delete(self, request, pk):
        services.remove_skill(self.get_object(request, pk))
        return Response(status=status.HTTP_204_NO_CONTENT)


class AssessmentView(APIView):
    permission_classes = [IsVerifiedStudent]
    throttle_classes = [AssessmentThrottle]

    @extend_schema(request=None, responses=serializers.AssessmentSerializer)
    def post(self, request, skill_id):
        """Start an attempt, or continue the one in progress."""
        skill = get_object_or_404(Skill, pk=skill_id, is_active=True)
        attempt, questions = services.start_assessment(request.user.profile, skill)
        return Response(
            serializers.AssessmentSerializer(
                {
                    "skill": skill,
                    "expires_at": attempt.expires_at,
                    "questions": questions,
                    "pass_percent": services.PASS_PERCENT,
                }
            ).data
        )

    @extend_schema(
        request=serializers.AssessmentSubmitSerializer, responses=serializers.AssessmentResultSerializer
    )
    def put(self, request, skill_id):
        """Submit answers for grading."""
        skill = get_object_or_404(Skill, pk=skill_id)
        answers = validated(serializers.AssessmentSubmitSerializer, request)["answers"]
        attempt = services.submit_assessment(request.user.profile, skill, answers)
        return Response(
            {"score": attempt.score, "passed": attempt.passed, "pass_percent": services.PASS_PERCENT}
        )
