from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics

from apps.core.permissions import IsVerifiedStudent
from apps.discovery.api import STUDENT_FILTERS
from apps.discovery.filters import filter_students
from apps.discovery.serializers import StudentCardSerializer, score_from_match, score_from_result
from apps.discovery.services import for_cards
from apps.profiles.models import StudentProfile
from apps.projects.services import for_project_cards

from . import services
from .models import Match
from .serializers import OpportunityMatchSerializer


@extend_schema(parameters=[*STUDENT_FILTERS, OpenApiParameter("reciprocal", str, enum=["true"])])
class LearningMatchView(generics.ListAPIView):
    """Students who can teach you something you want to learn, best match first."""

    permission_classes = [IsVerifiedStudent]
    serializer_class = StudentCardSerializer
    queryset = Match.objects.none()

    def list(self, request, *args, **kwargs):
        matches = services.learning_matches(request.user)
        people = filter_students(StudentProfile.objects.all(), request.query_params)
        matches = matches.filter(candidate__in=people)
        if request.query_params.get("reciprocal") == "true":
            matches = matches.filter(is_reciprocal=True)
        page = self.paginate_queryset(matches)
        found = {
            p.pk: p for p in for_cards(StudentProfile.objects.filter(pk__in=[m.candidate_id for m in page]))
        }
        context = {
            **self.get_serializer_context(),
            "scores": {m.candidate_id: score_from_match(m) for m in page},
        }
        cards = StudentCardSerializer([found[m.candidate_id] for m in page], many=True, context=context)
        return self.get_paginated_response(cards.data)


class OpportunityMatchView(generics.ListAPIView):
    """Projects, internships and challenges that need a skill you offer."""

    permission_classes = [IsVerifiedStudent]
    serializer_class = OpportunityMatchSerializer
    queryset = Match.objects.none()

    def list(self, request, *args, **kwargs):
        page = self.paginate_queryset(services.opportunity_matches(request.user))
        projects = {
            p.pk: p for p in for_project_cards([m["object"].pk for m in page if m["type"] == "project"])
        }
        rows = [
            {
                "type": m["type"],
                "match": score_from_result(m["result"]),
                "project": projects.get(m["object"].pk),
                "opportunity": m["object"] if m["type"] == "opportunity" else None,
            }
            for m in page
        ]
        context = self.get_serializer_context()
        return self.get_paginated_response(self.serializer_class(rows, many=True, context=context).data)
