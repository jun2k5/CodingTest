"""13편 실제 구현: py_webauthn으로 패스키 등록·로그인. 서버는 공개키와 사인 카운터만 저장한다."""
import json

from django.contrib.auth import get_user_model, login
from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from webauthn import (generate_authentication_options, generate_registration_options, options_to_json,
                      verify_authentication_response, verify_registration_response)
from webauthn.helpers import base64url_to_bytes
from webauthn.helpers.exceptions import InvalidAuthenticationResponse, InvalidRegistrationResponse
from webauthn.helpers.structs import UserVerificationRequirement

from .models import Passkey

RP_ID, RP_NAME, ORIGIN = "localhost", "LoginDemo", "http://localhost:8000"


def _body(request):
    return json.loads(request.body or "{}")


@require_POST
def register_options(request):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "로그인이 필요하다"}, status=401)
    opts = generate_registration_options(
        rp_id=RP_ID, rp_name=RP_NAME, user_id=str(request.user.pk).encode(), user_name=request.user.username)
    request.session["webauthn_challenge"] = opts.challenge.hex()
    return JsonResponse(json.loads(options_to_json(opts)))


@require_POST
def register_verify(request):
    challenge = request.session.pop("webauthn_challenge", None)
    if challenge is None or not request.user.is_authenticated:
        return JsonResponse({"error": "등록을 처음부터 다시"}, status=400)
    try:
        v = verify_registration_response(credential=_body(request), expected_challenge=bytes.fromhex(challenge),
                                         expected_rp_id=RP_ID, expected_origin=ORIGIN,
                                         require_user_verification=True)
    except InvalidRegistrationResponse as e:
        return JsonResponse({"error": str(e)}, status=400)
    Passkey.objects.create(user=request.user, credential_id=v.credential_id,
                           public_key=v.credential_public_key, sign_count=v.sign_count)
    return JsonResponse({"ok": True})


@require_POST
def login_options(request):
    opts = generate_authentication_options(rp_id=RP_ID, user_verification=UserVerificationRequirement.REQUIRED)
    request.session["webauthn_challenge"] = opts.challenge.hex()
    return JsonResponse(json.loads(options_to_json(opts)))


@require_POST
@transaction.atomic
def login_verify(request):
    challenge = request.session.pop("webauthn_challenge", None)   # challenge는 한 번만 쓴다
    body = _body(request)
    key = Passkey.objects.select_for_update().filter(credential_id=base64url_to_bytes(body.get("rawId", ""))).first()
    if challenge is None or key is None:
        return JsonResponse({"error": "로그인을 처음부터 다시"}, status=400)
    try:
        v = verify_authentication_response(
            credential=body, expected_challenge=bytes.fromhex(challenge), expected_rp_id=RP_ID,
            expected_origin=ORIGIN, credential_public_key=bytes(key.public_key),
            credential_current_sign_count=key.sign_count, require_user_verification=True)
    except InvalidAuthenticationResponse as e:
        return JsonResponse({"error": str(e)}, status=400)
    key.sign_count = v.new_sign_count
    key.save(update_fields=["sign_count"])
    login(request, key.user, backend="django.contrib.auth.backends.ModelBackend")
    return JsonResponse({"username": key.user.username})
