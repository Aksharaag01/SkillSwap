import logging

from django.core.cache import cache
from django.utils import timezone

from apps.accounts.models import User
from apps.core.dates import local_today

from .models import ActivityDay

logger = logging.getLogger(__name__)
SEEN_EVERY = 300  # seconds


class ActivityMiddleware:
    """Record that a user was active, with at most one write every five minutes."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if request.path.startswith("/api/v1/"):
            try:
                self.record(request.user)
            except Exception:
                logger.exception("Could not record activity")
        return response

    def record(self, user):
        if not user.is_authenticated or not cache.add(f"seen:{user.pk}", 1, SEEN_EVERY):
            return
        User.objects.filter(pk=user.pk).update(last_seen_at=timezone.now())
        ActivityDay.objects.get_or_create(user_id=user.pk, date=local_today())
