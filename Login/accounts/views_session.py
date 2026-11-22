"""03·04편 실제 구현: Django 세션 로그인. JSON API 형태로 만들었다."""
import json

from django.contrib.auth import authenticate, login, logout
from django.http import JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST


@require_GET
@ensure_csrf_cookie
def csrf(request):
    """csrftoken 쿠키를 내려 준다. 클라이언트는 이 값을 X-CSRFToken 헤더로 돌려보낸다."""
    from django.middleware.csrf import get_token

    return JsonResponse({"csrfToken": get_token(request)})


@require_POST
def session_login(request):
    body = json.loads(request.body or "{}")
    user = authenticate(request, username=body.get("username"), password=body.get("password"))
    if user is None:
        return JsonResponse({"error": "아이디 또는 비밀번호가 올바르지 않다"}, status=401)
    login(request, user)          # 세션 id를 새로 발급하고(세션 고정 방어) 사용자 id를 세션에 저장한다
    return JsonResponse({"username": user.username})


@require_GET
def session_me(request):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "로그인이 필요하다"}, status=401)
    return JsonResponse({"username": request.user.username})


@require_POST
def session_logout(request):
    logout(request)               # 서버 쪽 세션 데이터를 지우고 새 빈 세션으로 바꾼다
    return JsonResponse({"ok": True})
