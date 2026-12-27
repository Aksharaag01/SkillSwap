from django.core.cache import cache
from django.db import connection
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


class HealthView(APIView):
    """Used by the load balancer. Fails when PostgreSQL or Redis is unreachable."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = []

    @extend_schema(responses={200: dict})
    def get(self, request):
        checks = {}
        try:
            connection.ensure_connection()
            checks["database"] = "ok"
        except Exception:
            checks["database"] = "error"
        try:
            cache.set("health", 1, 5)
            checks["cache"] = "ok"
        except Exception:
            checks["cache"] = "error"
        healthy = all(value == "ok" for value in checks.values())
        return Response({"status": "ok" if healthy else "error", **checks}, status=200 if healthy else 503)
