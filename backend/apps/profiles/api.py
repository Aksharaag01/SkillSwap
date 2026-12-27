from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.api import PublicWriteView
from apps.accounts.serializers import TokenSerializer
from apps.core.http import validated
from apps.core.permissions import IsStudent
from apps.core.throttles import EmailThrottle, UploadThrottle

from . import serializers, services
from .models import Interest, StudentProfile


def own_profile(request):
    return (
        StudentProfile.objects.select_related("user", "institution", "department")
        .prefetch_related("interests", "availability")
        .get(user=request.user)
    )


class InterestListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = serializers.InterestSerializer
    queryset = Interest.objects.all()
    pagination_class = None


class ProfileView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsStudent]
    serializer_class = serializers.ProfileSerializer
    http_method_names = ["get", "patch", "head", "options"]

    def get_object(self):
        return own_profile(self.request)

    def patch(self, request, *args, **kwargs):
        super().patch(request, *args, **kwargs)
        return Response(self.get_serializer(self.get_object()).data)


class AvatarView(APIView):
    permission_classes = [IsStudent]
    parser_classes = [MultiPartParser]
    throttle_classes = [UploadThrottle]

    @extend_schema(request=serializers.AvatarSerializer, responses=serializers.ProfileSerializer)
    def post(self, request):
        services.set_avatar(request.user.profile, validated(serializers.AvatarSerializer, request)["avatar"])
        return Response(serializers.ProfileSerializer(own_profile(request)).data)

    @extend_schema(responses={204: None})
    def delete(self, request):
        services.remove_avatar(request.user.profile)
        return Response(status=status.HTTP_204_NO_CONTENT)


class AvailabilityView(APIView):
    permission_classes = [IsStudent]

    @extend_schema(
        request=serializers.AvailabilityUpdateSerializer, responses=serializers.AvailabilityUpdateSerializer
    )
    def put(self, request):
        data = validated(serializers.AvailabilityUpdateSerializer, request)
        services.set_availability(request.user.profile, data["slots"])
        slots = serializers.AvailabilitySerializer(request.user.profile.availability.all(), many=True)
        return Response({"slots": slots.data})


class CompleteOnboardingView(APIView):
    permission_classes = [IsStudent]

    @extend_schema(request=None, responses={204: None})
    def post(self, request):
        services.complete_onboarding(request.user.profile)
        return Response(status=status.HTTP_204_NO_CONTENT)


class CollegeEmailView(APIView):
    permission_classes = [IsStudent]
    throttle_classes = [EmailThrottle]

    @extend_schema(request=serializers.CollegeEmailSerializer, responses={204: None})
    def post(self, request):
        services.request_college_email(
            request.user.profile, **validated(serializers.CollegeEmailSerializer, request)
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class ConfirmCollegeEmailView(PublicWriteView):
    @extend_schema(request=TokenSerializer, responses={204: None})
    def post(self, request):
        services.confirm_college_email(**validated(TokenSerializer, request))
        return Response(status=status.HTTP_204_NO_CONTENT)


class VerificationView(APIView):
    permission_classes = [IsStudent]
    parser_classes = [MultiPartParser]
    throttle_classes = [UploadThrottle]

    @extend_schema(responses=serializers.VerificationSerializer(many=True))
    def get(self, request):
        items = request.user.profile.verification_requests.select_related("institution")
        return Response(serializers.VerificationSerializer(items.order_by("-created_at"), many=True).data)

    @extend_schema(
        request=serializers.VerificationSubmitSerializer, responses={201: serializers.VerificationSerializer}
    )
    def post(self, request):
        item = services.submit_verification(
            request.user.profile, **validated(serializers.VerificationSubmitSerializer, request)
        )
        return Response(serializers.VerificationSerializer(item).data, status=status.HTTP_201_CREATED)
