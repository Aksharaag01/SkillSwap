from hashlib import sha256

from rest_framework.throttling import SimpleRateThrottle


class WriteThrottle(SimpleRateThrottle):
    """Counts only writes. Subclasses name a rate from DEFAULT_THROTTLE_RATES."""

    scope = ""

    def get_cache_key(self, request, view):
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return None
        ident = request.user.pk if request.user.is_authenticated else self.get_ident(request)
        return self.cache_format % {"scope": self.scope, "ident": ident}


class AccountThrottle(WriteThrottle):
    """Counts per account named in the form, not per address: a whole campus can share one address."""

    def get_cache_key(self, request, view):
        email = request.data.get("email") if hasattr(request.data, "get") else None
        if request.user.is_authenticated or not isinstance(email, str):
            return super().get_cache_key(request, view)
        account = sha256(f"{self.origin(request)}{email.strip().lower()}".encode()).hexdigest()
        return self.cache_format % {"scope": self.scope, "ident": account}

    def origin(self, request):
        return ""


class LoginThrottle(AccountThrottle):
    """Per address and account, so that nobody can lock another person out from elsewhere."""

    scope = "login"

    def origin(self, request):
        return self.get_ident(request)


class NetworkThrottle(WriteThrottle):
    """The wider limit for one address, against guessing across many accounts."""

    scope = "network"


class RegisterThrottle(WriteThrottle):
    scope = "register"


class EmailThrottle(AccountThrottle):
    """Protects each inbox, wherever the requests come from."""

    scope = "email"


class OutreachThrottle(WriteThrottle):
    """Requests, invitations and anything else that reaches another person."""

    scope = "outreach"


class AssessmentThrottle(WriteThrottle):
    scope = "assessment"


class ReportThrottle(WriteThrottle):
    scope = "report"


class UploadThrottle(WriteThrottle):
    scope = "upload"
