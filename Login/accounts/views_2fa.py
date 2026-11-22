"""12편 실제 구현: 비밀번호 + TOTP 2단계 로그인(pyotp). 백업 코드 포함."""
import json
import secrets

import pyotp
from django.contrib.auth import authenticate, get_user_model, login
from django.db import transaction
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import BackupCode, TOTPDevice, hash_key

ISSUER = "LoginDemo"
PENDING = "pre_2fa_user_id"


def _body(request):
    return json.loads(request.body or "{}")


def match_step(device, code: str) -> int | None:
    """앞뒤 한 칸(30초)까지 허용하고, 이미 쓴 칸 이하는 거부한다. 맞은 칸 번호를 돌려준다."""
    totp = pyotp.TOTP(device.secret)
    current = totp.timecode(timezone.now())
    for s in range(current - 1, current + 2):
        if s > device.last_used_step and secrets.compare_digest(totp.generate_otp(s), code):
            return s
    return None


@require_POST
def setup(request):
    """이미 로그인한 사용자가 인증 앱을 등록한다. QR 코드에 담을 otpauth:// URI를 준다."""
    if not request.user.is_authenticated:
        return JsonResponse({"error": "로그인이 필요하다"}, status=401)
    secret = pyotp.random_base32()
    TOTPDevice.objects.update_or_create(user=request.user, defaults={"secret": secret, "confirmed": False})
    uri = pyotp.TOTP(secret).provisioning_uri(name=request.user.email or request.user.username, issuer_name=ISSUER)
    return JsonResponse({"otpauth_uri": uri})


@require_POST
def confirm(request):
    """첫 코드를 맞혀야 등록이 끝난다(시계·입력 오류로 잠기는 것 방지). 이때 백업 코드를 한 번 보여 준다."""
    device = TOTPDevice.objects.filter(user=request.user, confirmed=False).first()
    matched = device and match_step(device, str(_body(request).get("code", "")))
    if not matched:
        return JsonResponse({"error": "코드가 올바르지 않다"}, status=400)
    device.confirmed = True
    device.last_used_step = matched              # 등록 확인에 쓴 코드도 로그인에 다시 쓸 수 없게
    device.save()
    codes = [secrets.token_hex(5) for _ in range(8)]
    BackupCode.objects.filter(user=request.user).delete()
    BackupCode.objects.bulk_create(BackupCode(user=request.user, code_hash=hash_key(c)) for c in codes)
    return JsonResponse({"backup_codes": codes})


@require_POST
def login_password(request):
    """1단계: 비밀번호. 2단계가 켜진 사용자는 아직 로그인시키지 않고 '대기' 상태만 세션에 둔다."""
    body = _body(request)
    user = authenticate(request, username=body.get("username"), password=body.get("password"))
    if user is None:
        return JsonResponse({"error": "아이디 또는 비밀번호가 올바르지 않다"}, status=401)
    if TOTPDevice.objects.filter(user=user, confirmed=True).exists():
        request.session.cycle_key()
        request.session[PENDING] = user.pk
        return JsonResponse({"otp_required": True})
    login(request, user)
    return JsonResponse({"username": user.username})


@require_POST
@transaction.atomic
def login_otp(request):
    """2단계: TOTP. 같은 30초 칸의 코드는 한 번만 받는다."""
    uid = request.session.get(PENDING)
    device = TOTPDevice.objects.select_for_update().filter(user_id=uid, confirmed=True).first()
    if device is None:
        return JsonResponse({"error": "1단계부터 다시"}, status=400)
    matched = match_step(device, str(_body(request).get("code", "")))
    if matched is None:
        return JsonResponse({"error": "코드가 올바르지 않다"}, status=400)
    device.last_used_step = matched
    device.save(update_fields=["last_used_step"])
    return _finish(request, device.user)


@require_POST
@transaction.atomic
def login_backup(request):
    uid = request.session.get(PENDING)
    code = BackupCode.objects.select_for_update().filter(
        user_id=uid, used_at__isnull=True, code_hash=hash_key(str(_body(request).get("code", "")))).first()
    if code is None:
        return JsonResponse({"error": "코드가 올바르지 않다"}, status=400)
    code.used_at = timezone.now()
    code.save(update_fields=["used_at"])
    return _finish(request, code.user)


def _finish(request, user):
    request.session.pop(PENDING, None)
    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    return JsonResponse({"username": user.username})
