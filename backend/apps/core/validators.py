from urllib.parse import urlsplit

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.utils.deconstruct import deconstructible

_check_url = URLValidator(schemes=["http", "https"])


def http_url(value):
    """A web link. A plain function, because DRF drops URLValidator instances from URL fields."""
    _check_url(value)


@deconstructible
class HostURLValidator:
    """An https link on one site, for example a GitHub profile."""

    def __init__(self, host: str, label: str):
        self.host, self.label = host, label

    def __call__(self, value):
        http_url(value)
        parts = urlsplit(value)
        hostname = (parts.hostname or "").lower()
        if (
            parts.scheme != "https"
            or hostname not in (self.host, f"www.{self.host}")
            or parts.path in ("", "/")
        ):
            raise ValidationError(f"Enter a {self.label} link that starts with https://{self.host}/")

    def __eq__(self, other):
        return isinstance(other, HostURLValidator) and (self.host, self.label) == (other.host, other.label)

    __hash__ = None


github_url = HostURLValidator("github.com", "GitHub")
linkedin_url = HostURLValidator("linkedin.com", "LinkedIn")
