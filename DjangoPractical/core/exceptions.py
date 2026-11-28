"""모든 에러 응답을 같은 모양으로 만든다(02편).

{"error": {"code": "validation_error", "message": "...", "details": {...}}}
"""
from django.http import Http404
from rest_framework import exceptions, status
from rest_framework.response import Response
from rest_framework.views import exception_handler

CODES = {
    status.HTTP_400_BAD_REQUEST: "validation_error",
    status.HTTP_401_UNAUTHORIZED: "not_authenticated",
    status.HTTP_403_FORBIDDEN: "permission_denied",
    status.HTTP_404_NOT_FOUND: "not_found",
    status.HTTP_405_METHOD_NOT_ALLOWED: "method_not_allowed",
    status.HTTP_406_NOT_ACCEPTABLE: "not_acceptable",
    status.HTTP_409_CONFLICT: "conflict",
    status.HTTP_415_UNSUPPORTED_MEDIA_TYPE: "unsupported_media_type",
    status.HTTP_429_TOO_MANY_REQUESTS: "throttled",
}


class Conflict(exceptions.APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "현재 상태에서는 할 수 없는 요청이다."
    default_code = "conflict"


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return None  # 처리하지 못한 예외는 500으로 그대로 올린다
    code = CODES.get(response.status_code, "error")
    if isinstance(exc, exceptions.ValidationError):
        message, details = "입력값이 올바르지 않다.", response.data
    elif isinstance(exc, Http404):
        message, details = "대상을 찾을 수 없다.", None
    else:
        message, details = str(response.data.get("detail", "")), None
    body = {"error": {"code": code, "message": message}}
    if details is not None:
        body["error"]["details"] = details
    return Response(body, status=response.status_code, headers=_keep_headers(response))


def _keep_headers(response):
    keep = ("WWW-Authenticate", "Allow", "Retry-After")
    return {k: response[k] for k in keep if k in response}
