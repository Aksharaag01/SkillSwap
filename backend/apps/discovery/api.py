from django.db.models import Q
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.collaboration.services import connections, relationship
from apps.core.permissions import IsVerifiedStudent
from apps.matching.services import visible_to
from apps.profiles.models import StudentProfile

from . import serializers, services
from .filters import FILTER_PARAMETERS, filter_students

STUDENT_FILTERS = [OpenApiParameter(name, str, description=text) for name, text in FILTER_PARAMETERS.items()]
SORTS = {
    "reputation": ("-reputation_score", "pk"),
    "active": ("-user__last_seen_at", "pk"),
    "name": ("user__full_name", "pk"),
}


@extend_schema(parameters=[*STUDENT_FILTERS, OpenApiParameter("sort", str, enum=list(SORTS))])
class StudentListView(generics.ListAPIView):
    permission_classes = [IsVerifiedStudent]
    serializer_class = serializers.StudentCardSerializer
    queryset = StudentProfile.objects.none()

    def get_queryset(self):
        people = filter_students(visible_to(self.request.user), self.request.query_params)
        sort = SORTS.get(self.request.query_params.get("sort"), SORTS["reputation"])
        return services.for_cards(people).order_by(*sort)

    def list(self, request, *args, **kwargs):
        page = self.paginate_queryset(self.get_queryset())
        context = {**self.get_serializer_context(), "scores": services.scores_for(request.user, page)}
        return self.get_paginated_response(self.serializer_class(page, many=True, context=context).data)


class StudentSectionsView(APIView):
    permission_classes = [IsVerifiedStudent]

    @extend_schema(responses=serializers.SectionsSerializer)
    def get(self, request):
        sections = services.sections(request.user)
        everyone = {p.pk: p for group in sections.values() for p in group}
        context = {"scores": services.scores_for(request.user, everyone.values())}
        return Response(serializers.SectionsSerializer(sections, context=context).data)


class StudentDetailView(APIView):
    permission_classes = [IsVerifiedStudent]

    @extend_schema(responses=serializers.StudentDetailSerializer)
    def get(self, request, handle):
        # People you are connected with stay visible after they leave discovery.
        people = StudentProfile.objects.filter(
            Q(pk__in=visible_to(request.user).values("pk"))
            | Q(user__in=connections(request.user).values("pk"))
        )
        profile = get_object_or_404(services.for_cards(people).prefetch_related("interests"), handle=handle)
        context = {
            "scores": services.scores_for(request.user, [profile]),
            "relationship": relationship(request.user, profile.user),
        }
        return Response(serializers.StudentDetailSerializer(profile, context=context).data)
