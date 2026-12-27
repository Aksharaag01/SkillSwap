from django.contrib.auth import login, logout, update_session_auth_hash
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.exceptions import DomainError
from apps.core.http import validated
from apps.core.throttles import EmailThrottle, LoginThrottle, NetworkThrottle, RegisterThrottle

from . import serializers, services
from .models import User
from .serializers import PERSON_RELATED, MeSerializer, PersonSerializer


def me(user):
    return MeSerializer(User.objects.select_related(*PERSON_RELATED).get(pk=user.pk)).data


@method_decorator(csrf_protect, name="dispatch")
class PublicWriteView(APIView):
    """DRF checks CSRF only for logged-in users. Login and registration need it too."""

    permission_classes = [AllowAny]


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CsrfView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(responses={204: None})
    def get(self, request):
        return Response(status=status.HTTP_204_NO_CONTENT)


class RegisterView(PublicWriteView):
    throttle_classes = [RegisterThrottle]

    @extend_schema(request=serializers.RegisterSerializer, responses={201: MeSerializer})
    def post(self, request):
        user = services.register(**validated(serializers.RegisterSerializer, request))
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        return Response(me(user), status=status.HTTP_201_CREATED)


class LoginView(PublicWriteView):
    throttle_classes = [LoginThrottle, NetworkThrottle]

    @extend_schema(request=serializers.LoginSerializer, responses=MeSerializer)
    def post(self, request):
        user = services.log_in(request, **validated(serializers.LoginSerializer, request))
        login(request, user)
        return Response(me(user))


class LogoutView(APIView):
    @extend_schema(request=None, responses={204: None})
    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    @extend_schema(responses=MeSerializer)
    def get(self, request):
        return Response(me(request.user))


class VerifyEmailView(PublicWriteView):
    @extend_schema(request=serializers.TokenSerializer, responses={204: None})
    def post(self, request):
        services.verify_email(**validated(serializers.TokenSerializer, request))
        return Response(status=status.HTTP_204_NO_CONTENT)


class ResendVerificationView(APIView):
    throttle_classes = [EmailThrottle]

    @extend_schema(request=None, responses={204: None})
    def post(self, request):
        if request.user.email_verified_at:
            raise DomainError("already_verified", "Your email is already confirmed.")
        services.send_verification_email(request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ForgotPasswordView(PublicWriteView):
    throttle_classes = [EmailThrottle, NetworkThrottle]

    @extend_schema(request=serializers.EmailSerializer, responses={204: None})
    def post(self, request):
        services.request_password_reset(**validated(serializers.EmailSerializer, request))
        return Response(status=status.HTTP_204_NO_CONTENT)


class ResetPasswordView(PublicWriteView):
    throttle_classes = [NetworkThrottle]

    @extend_schema(request=serializers.ResetPasswordSerializer, responses={204: None})
    def post(self, request):
        services.reset_password(**validated(serializers.ResetPasswordSerializer, request))
        return Response(status=status.HTTP_204_NO_CONTENT)


class ChangePasswordView(APIView):
    throttle_classes = [LoginThrottle]

    @extend_schema(request=serializers.ChangePasswordSerializer, responses={204: None})
    def post(self, request):
        services.change_password(request.user, **validated(serializers.ChangePasswordSerializer, request))
        update_session_auth_hash(request, request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)


class DeleteAccountView(APIView):
    throttle_classes = [LoginThrottle]

    @extend_schema(request=serializers.PasswordSerializer, responses={204: None})
    def post(self, request):
        services.delete_account(request.user, **validated(serializers.PasswordSerializer, request))
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class BlockListView(generics.ListAPIView):
    serializer_class = PersonSerializer
    queryset = User.objects.none()
    pagination_class = None

    def get_queryset(self):
        return (
            User.objects.filter(blocks_received__blocker=self.request.user)
            .select_related(*PERSON_RELATED)
            .order_by("full_name")
        )

    @extend_schema(request=serializers.UserIdSerializer, responses={204: None})
    def post(self, request):
        data = validated(serializers.UserIdSerializer, request)
        target = get_object_or_404(User, pk=data["user_id"], deleted_at__isnull=True)
        services.block_user(request.user, target)
        return Response(status=status.HTTP_204_NO_CONTENT)


class BlockDetailView(APIView):
    @extend_schema(responses={204: None})
    def delete(self, request, user_id):
        services.unblock_user(request.user, user_id)
        return Response(status=status.HTTP_204_NO_CONTENT)
