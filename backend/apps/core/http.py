def validated(serializer_class, request, **kwargs) -> dict:
    """Validate the request body and return clean values. Invalid input becomes a 400."""
    serializer = serializer_class(data=request.data, **kwargs)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


def csrf_failure(request, reason=""):
    from django.http import JsonResponse

    from .exceptions import error_body

    message = "Your session changed. Reload the page and try again."
    return JsonResponse(error_body("csrf_failed", message), status=403)
