"""11편 실제 구현: 매직 링크와 이메일 OTP. 로그인이 끝나면 Django 세션(03편)을 발급한다."""
import hmac
import json
import secrets

from django.contrib.auth import get_user_model, login
from django.core.mail import send_mail
from django.db import transaction
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .models import LoginToken, hash_key

LINK_TTL, OTP_TTL = 15 * 60, 5 * 60
SAME_ANSWER = {"message": "가입된 이메일이면 메일을 보냈다"}     # 가입 여부를 드러내지 않는다


def _user(email):
    return get_user_model().objects.filter(email__iexact=email, is_active=True).first()


def _body(request):
    return json.loads(request.body or "{}")


@require_POST
def magic_request(request):
    user = _user(_body(request).get("email", ""))
    if user:
        raw = secrets.token_urlsafe(32)
        LoginToken.issue(user, LoginToken.LINK, raw, LINK_TTL)
        send_mail("로그인 링크", f"http://localhost:8000/magic/verify/?token={raw}", None, [user.email])
    return JsonResponse(SAME_ANSWER)


def _find_link(raw):
    t = LoginToken.objects.filter(purpose=LoginToken.LINK, token_hash=hash_key(raw or "")).first()
    return t if t and t.usable() else None


@require_GET
def magic_verify_page(request):
    """메일 보안 스캐너가 링크를 미리 열어도 토큰이 소모되지 않게, GET은 확인 화면만 보여 준다."""
    if _find_link(request.GET.get("token")) is None:
        return JsonResponse({"error": "만료되었거나 이미 쓴 링크"}, status=400)
    return JsonResponse({"confirm": "로그인 버튼을 누르면 POST로 완료된다"})


@require_POST
@transaction.atomic
def magic_verify(request):
    raw = _body(request).get("token", "")
    t = LoginToken.objects.select_for_update().filter(purpose=LoginToken.LINK, token_hash=hash_key(raw)).first()
    if t is None or not t.usable():
        return JsonResponse({"error": "만료되었거나 이미 쓴 링크"}, status=400)
    t.used_at = timezone.now()
    t.save(update_fields=["used_at"])
    login(request, t.user, backend="django.contrib.auth.backends.ModelBackend")
    return JsonResponse({"username": t.user.username})


@require_POST
def otp_request(request):
    user = _user(_body(request).get("email", ""))
    if user:
        code = f"{secrets.randbelow(10**6):06d}"
        LoginToken.issue(user, LoginToken.OTP, code, OTP_TTL)
        send_mail("로그인 코드", f"코드: {code}", None, [user.email])
    return JsonResponse(SAME_ANSWER)


@require_POST
@transaction.atomic
def otp_verify(request):
    body = _body(request)
    user = _user(body.get("email", ""))
    t = (LoginToken.objects.select_for_update().filter(user=user, purpose=LoginToken.OTP).first()
         if user else None)
    if t is None or not t.usable() or t.attempts >= LoginToken.MAX_OTP_ATTEMPTS:
        return JsonResponse({"error": "코드를 다시 요청한다"}, status=400)
    t.attempts += 1                                    # 맞든 틀리든 시도 횟수를 먼저 올린다
    ok = hmac.compare_digest(t.token_hash, hash_key(str(body.get("code", ""))))
    if ok:
        t.used_at = timezone.now()
    t.save(update_fields=["attempts", "used_at"])
    if not ok:
        return JsonResponse({"error": "코드가 올바르지 않다"}, status=400)
    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    return JsonResponse({"username": user.username})
