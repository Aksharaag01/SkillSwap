from django.db import IntegrityError, transaction
from django.http import Http404
from drf_spectacular.utils import extend_schema
from rest_framework import generics, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.exceptions import InvalidInput
from apps.core.permissions import IsStudent

from . import serializers, services
from .models import Achievement, Portfolio, PortfolioRepository


class PortfolioView(APIView):
    """A portfolio page. Who can open it depends on the owner's visibility setting."""

    permission_classes = [AllowAny]

    @extend_schema(responses=serializers.PortfolioSerializer)
    def get(self, request, handle):
        try:
            portfolio = services.find_for_viewer(request.user, handle)
        except Portfolio.DoesNotExist as exc:
            raise Http404 from exc
        context = {"viewer_id": request.user.pk, "owner_id": portfolio.student.user_id}
        return Response(serializers.PortfolioSerializer(services.contents(portfolio), context=context).data)


class PortfolioSettingsView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsStudent]
    serializer_class = serializers.PortfolioSettingsSerializer
    http_method_names = ["get", "patch", "head", "options"]

    def get_object(self):
        return self.request.user.profile.portfolio


class RepositoryViewSet(viewsets.ModelViewSet):
    permission_classes = [IsStudent]
    serializer_class = serializers.RepositorySerializer
    queryset = PortfolioRepository.objects.none()
    pagination_class = None
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_queryset(self):
        return PortfolioRepository.objects.filter(portfolio__student__user=self.request.user)

    def _save(self, serializer, **kwargs):
        try:
            with transaction.atomic():
                serializer.save(**kwargs)
        except IntegrityError as exc:
            raise InvalidInput("url", "This repository is already in your portfolio.") from exc

    def perform_create(self, serializer):
        services.check_room(self.get_queryset())
        self._save(serializer, portfolio=self.request.user.profile.portfolio)

    def perform_update(self, serializer):
        self._save(serializer)


class AchievementViewSet(viewsets.ModelViewSet):
    permission_classes = [IsStudent]
    serializer_class = serializers.AchievementSerializer
    queryset = Achievement.objects.none()
    pagination_class = None
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_queryset(self):
        return Achievement.objects.filter(student__user=self.request.user).select_related("student__user")

    def perform_create(self, serializer):
        serializer.instance = services.save_achievement(
            self.request.user.profile, **serializer.validated_data
        )

    def perform_update(self, serializer):
        services.save_achievement(self.request.user.profile, serializer.instance, **serializer.validated_data)

    def perform_destroy(self, instance):
        from apps.reputation.services import refresh_score

        instance.delete()
        refresh_score(self.request.user)

    @extend_schema(request=None, responses=serializers.AchievementSerializer)
    @action(detail=True, methods=["post"], url_path="request-review")
    def request_review(self, request, pk=None):
        item = services.request_achievement_review(self.get_object())
        return Response(self.get_serializer(item).data)
