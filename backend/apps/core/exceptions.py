"""One error shape for the whole API: {"error": {code, message, fields}}."""

import logging

from django.core.exceptions import PermissionDenied
from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import Http404
from rest_framework import exceptions, status
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

logger = logging.getLogger(__name__)


class DomainError(Exception):
    """A business rule refused the action. Raised by services, never by views."""

    status_code = status.HTTP_409_CONFLICT

    def __init__(self, code: str, message: str, status_code: int | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        if status_code:
            self.status_code = status_code


class NotAllowed(DomainError):
    status_code = status.HTTP_403_FORBIDDEN

    def __init__(self, message="You are not allowed to do that.", code="not_allowed"):
        super().__init__(code, message)


class InvalidInput(DomainError):
    status_code = status.HTTP_400_BAD_REQUEST

    def __init__(self, field: str, message: str):
        super().__init__("invalid", message)
        self.fields = {field: [message]}


def _first_message(detail):
    if isinstance(detail, dict):
        return _first_message(next(iter(detail.values()), "Invalid input."))
    if isinstance(detail, list):
        return _first_message(detail[0]) if detail else "Invalid input."
    return str(detail)


def error_body(code, message, fields=None):
    return {"error": {"code": code, "message": message, "fields": fields or {}}}


def exception_handler(exc, context):
    if isinstance(exc, DomainError):
        return Response(
            error_body(exc.code, exc.message, getattr(exc, "fields", None)), status=exc.status_code
        )
    if isinstance(exc, DjangoValidationError):
        exc = exceptions.ValidationError(
            exc.message_dict if hasattr(exc, "error_dict") else {"non_field_errors": exc.messages}
        )
    elif isinstance(exc, Http404):
        exc = exceptions.NotFound("Not found.")
    elif isinstance(exc, PermissionDenied):
        exc = exceptions.PermissionDenied()

    response = drf_exception_handler(exc, context)
    if response is None:
        return None  # Django logs it and returns a 500.
    if isinstance(exc, exceptions.ValidationError):
        fields = exc.detail if isinstance(exc.detail, dict) else {"non_field_errors": exc.detail}
        response.data = error_body("invalid", _first_message(exc.detail), fields)
    elif isinstance(exc, exceptions.Throttled):
        wait = int(exc.wait or 0)
        response.data = error_body("rate_limited", f"Too many attempts. Try again in {max(wait, 1)} seconds.")
    else:
        response.data = error_body(exc.get_codes(), _first_message(exc.detail))
    return response
