from django.db.models import Q
from rest_framework import generics
from rest_framework.permissions import AllowAny

from .models import Department, Institution
from .serializers import DepartmentSerializer, InstitutionSerializer


class InstitutionListView(generics.ListAPIView):
    """Active colleges. Use ?q= to search by name or city."""

    permission_classes = [AllowAny]
    serializer_class = InstitutionSerializer

    def get_queryset(self):
        queryset = Institution.objects.filter(is_active=True)
        if query := self.request.query_params.get("q", "").strip():
            queryset = queryset.filter(
                Q(name__icontains=query) | Q(short_name__icontains=query) | Q(city__icontains=query)
            )
        return queryset


class DepartmentListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = DepartmentSerializer
    queryset = Department.objects.all()
    pagination_class = None
