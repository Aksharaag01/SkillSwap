from django.http import Http404
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.serializers import PERSON_RELATED, PersonSerializer, person_related
from apps.core.http import validated
from apps.core.permissions import IsVerifiedStudent
from apps.core.throttles import OutreachThrottle

from . import serializers, services
from .models import CollaborationRequest, LearningSession

RequestStatus = CollaborationRequest.Status
SessionStatus = LearningSession.Status


class ConnectionListView(generics.ListAPIView):
    """People the user can chat and schedule with."""

    permission_classes = [IsVerifiedStudent]
    queryset = User.objects.none()
    serializer_class = PersonSerializer
    pagination_class = None

    def get_queryset(self):
        return services.connections(self.request.user).select_related(*PERSON_RELATED).order_by("full_name")


@extend_schema(
    parameters=[
        OpenApiParameter("box", str, enum=["received", "sent"]),
        OpenApiParameter("status", str, enum=[*RequestStatus.values, "HISTORY"]),
    ]
)
class RequestListView(generics.ListAPIView):
    permission_classes = [IsVerifiedStudent]
    throttle_classes = [OutreachThrottle]
    queryset = CollaborationRequest.objects.none()
    serializer_class = serializers.RequestSerializer

    def get_queryset(self):
        user, params = self.request.user, self.request.query_params
        owned = {"sender": user} if params.get("box") == "sent" else {"recipient": user}
        queryset = CollaborationRequest.objects.filter(**owned).select_related(
            "skill", "offered_skill", *person_related("sender", "recipient")
        )
        wanted = params.get("status")
        if wanted == "HISTORY":
            queryset = queryset.exclude(status=RequestStatus.PENDING)
        elif wanted in RequestStatus.values:
            queryset = queryset.filter(status=wanted)
        return queryset

    @extend_schema(
        request=serializers.RequestCreateSerializer, responses={201: serializers.RequestSerializer}
    )
    def post(self, request):
        item = services.send_request(request.user, **validated(serializers.RequestCreateSerializer, request))
        return Response(serializers.RequestSerializer(item).data, status=status.HTTP_201_CREATED)


class RequestActionView(APIView):
    """`verb` is set in urls.py: accept, reject or cancel."""

    permission_classes = [IsVerifiedStudent]
    verb = None

    @extend_schema(request=None, responses=serializers.RequestSerializer)
    def post(self, request, pk):
        handler = {
            "accept": services.accept_request,
            "reject": services.reject_request,
            "cancel": services.cancel_request,
        }[self.verb]
        try:
            item = handler(request.user, pk)
        except CollaborationRequest.DoesNotExist as exc:
            raise Http404 from exc
        return Response(serializers.RequestSerializer(item).data)


def session_output(session, user):
    return serializers.SessionSerializer(session, context={"user": user}).data


@extend_schema(
    parameters=[
        OpenApiParameter("tab", str, enum=["upcoming", "proposals", "to_confirm", "completed", "all"]),
        OpenApiParameter("from", str, description="ISO time. Sessions ending after it."),
        OpenApiParameter("to", str, description="ISO time. Sessions starting before it."),
    ]
)
class SessionListView(generics.ListAPIView):
    permission_classes = [IsVerifiedStudent]
    throttle_classes = [OutreachThrottle]
    queryset = LearningSession.objects.none()
    serializer_class = serializers.SessionSerializer

    def get_serializer_context(self):
        return {**super().get_serializer_context(), "user": self.request.user}

    def get_queryset(self):
        from rest_framework.fields import DateTimeField

        user, params, now = self.request.user, self.request.query_params, timezone.now()
        queryset = LearningSession.involving(user).select_related(
            "skill", *person_related("organizer", "partner")
        )
        if start := params.get("from"):
            queryset = queryset.filter(ends_at__gt=DateTimeField().run_validation(start))
        if end := params.get("to"):
            queryset = queryset.filter(starts_at__lt=DateTimeField().run_validation(end))
        tab = params.get("tab", "upcoming")
        if tab == "upcoming":
            return queryset.filter(status=SessionStatus.ACCEPTED, ends_at__gt=now)
        if tab == "proposals":
            return queryset.filter(status=SessionStatus.PROPOSED)
        if tab == "to_confirm":
            return queryset.filter(status=SessionStatus.ACCEPTED, ends_at__lte=now)
        if tab == "completed":
            return queryset.filter(status=SessionStatus.COMPLETED).order_by("-starts_at")
        return queryset

    @extend_schema(
        request=serializers.SessionCreateSerializer, responses={201: serializers.SessionSerializer}
    )
    def post(self, request):
        session = services.propose_session(
            request.user, **validated(serializers.SessionCreateSerializer, request)
        )
        return Response(session_output(session, request.user), status=status.HTTP_201_CREATED)


class SessionActionView(APIView):
    """`verb` is set in urls.py: accept, reject, cancel or confirm."""

    permission_classes = [IsVerifiedStudent]
    verb = None

    def run(self, request, pk):
        return {
            "accept": services.accept_session,
            "reject": services.reject_session,
            "cancel": services.cancel_session,
            "confirm": services.confirm_session,
        }[self.verb](request.user, pk)

    @extend_schema(request=None, responses=serializers.SessionSerializer)
    def post(self, request, pk):
        try:
            session = self.run(request, pk)
        except LearningSession.DoesNotExist as exc:
            raise Http404 from exc
        return Response(session_output(session, request.user))


class SessionRescheduleView(SessionActionView):
    def run(self, request, pk):
        return services.reschedule_session(
            request.user, pk, **validated(serializers.RescheduleSerializer, request)
        )

    @extend_schema(request=serializers.RescheduleSerializer, responses=serializers.SessionSerializer)
    def post(self, request, pk):
        return super().post(request, pk)
