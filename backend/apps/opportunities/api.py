from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics

from apps.core.permissions import IsVerifiedStudent
from apps.matching.services import open_opportunities

from .models import Opportunity
from .serializers import OpportunitySerializer


@extend_schema(parameters=[OpenApiParameter("kind", str, enum=Opportunity.Kind.values)])
class OpportunityListView(generics.ListAPIView):
    permission_classes = [IsVerifiedStudent]
    serializer_class = OpportunitySerializer

    def get_queryset(self):
        queryset = open_opportunities().prefetch_related("skills")
        if (kind := self.request.query_params.get("kind")) in Opportunity.Kind.values:
            queryset = queryset.filter(kind=kind)
        return queryset
