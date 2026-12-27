from drf_spectacular.authentication import SessionScheme
from rest_framework import authentication


class SessionAuthentication(authentication.SessionAuthentication):
    """Session login that answers 401, not 403, when nobody is logged in."""

    def authenticate_header(self, request):
        return "Session"


class SessionAuthenticationScheme(SessionScheme):
    target_class = "apps.core.authentication.SessionAuthentication"
    name = "sessionCookie"
