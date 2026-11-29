"""07편: CORS 동작을 보이기 위한 최소 미들웨어(실서비스에서는 검증된 패키지를 쓴다).

/api/cors/ 경로만 대상으로, 허용 목록에 있는 Origin에게만 Access-Control-Allow-* 헤더를 붙인다.
"""
from django.conf import settings
from django.http import HttpResponse


class SimpleCorsMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not request.path.startswith("/api/cors/"):
            return self.get_response(request)
        origin = request.headers.get("Origin")
        allowed = origin in settings.CORS_ALLOWED_ORIGINS
        if request.method == "OPTIONS" and "Access-Control-Request-Method" in request.headers:
            response = HttpResponse(status=204)  # 사전 요청(preflight)
            if allowed:
                response["Access-Control-Allow-Methods"] = "GET, PUT"
                response["Access-Control-Allow-Headers"] = "Content-Type, X-CSRFToken"
                response["Access-Control-Max-Age"] = "600"
        else:
            response = self.get_response(request)
        if allowed:
            response["Access-Control-Allow-Origin"] = origin
            response["Access-Control-Allow-Credentials"] = "true"
            response["Vary"] = "Origin"
        return response
