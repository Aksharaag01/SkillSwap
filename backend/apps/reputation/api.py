from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.serializers import person_related
from apps.core.http import validated
from apps.core.permissions import IsStudent, IsVerifiedStudent

from . import serializers, services
from .models import Review


def visible_reviews(user):
    return Review.objects.filter(reviewee=user, hidden_at__isnull=True).select_related(
        "session__skill", "project", *person_related("reviewer")
    )


class ReviewListView(generics.ListAPIView):
    """Feedback I received."""

    permission_classes = [IsVerifiedStudent]
    queryset = Review.objects.none()
    serializer_class = serializers.ReviewSerializer

    def get_queryset(self):
        return visible_reviews(self.request.user)

    @extend_schema(request=serializers.ReviewCreateSerializer, responses={201: serializers.ReviewSerializer})
    def post(self, request):
        review = services.create_review(
            request.user, **validated(serializers.ReviewCreateSerializer, request)
        )
        return Response(serializers.ReviewSerializer(review).data, status=status.HTTP_201_CREATED)


class PendingReviewsView(APIView):
    permission_classes = [IsVerifiedStudent]

    @extend_schema(responses=serializers.PendingReviewSerializer(many=True))
    def get(self, request):
        items = services.pending_reviews(request.user)
        return Response(serializers.PendingReviewSerializer(items, many=True).data)


class ReputationView(APIView):
    permission_classes = [IsStudent]

    @extend_schema(responses=serializers.ReputationSerializer)
    def get(self, request):
        return Response(serializers.ReputationSerializer(services.breakdown(request.user)).data)
