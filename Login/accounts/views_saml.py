"""10편 실제 구현: python3-saml로 SP(서비스 제공자)를 만든다. IdP는 로컬 Keycloak."""
from functools import lru_cache

from django.conf import settings
from django.contrib.auth import get_user_model, login
from django.http import HttpResponseRedirect, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from onelogin.saml2.auth import OneLogin_Saml2_Auth
from onelogin.saml2.idp_metadata_parser import OneLogin_Saml2_IdPMetadataParser

from .models import SocialAccount

SP_ENTITY = "http://localhost:8000/saml/metadata/"
ACS_URL = "http://localhost:8000/saml/acs/"


@lru_cache
def saml_settings() -> dict:
    kc = settings.KEYCLOAK
    # IdP 메타데이터(엔드포인트·서명 인증서)를 Keycloak에서 받아 온다
    idp = OneLogin_Saml2_IdPMetadataParser.parse_remote(
        f"{kc['BASE']}/realms/{kc['REALM']}/protocol/saml/descriptor")
    merged = OneLogin_Saml2_IdPMetadataParser.merge_settings({
        "strict": True,                                       # Destination·Audience·시간·InResponseTo 검사
        "sp": {
            "entityId": SP_ENTITY,
            "assertionConsumerService": {
                "url": ACS_URL, "binding": "urn:oasis:names:tc:SAML:2.0:bindings:HTTP-POST"},
            "NameIDFormat": "urn:oasis:names:tc:SAML:1.1:nameid-format:unspecified",
        },
        "security": {"wantAssertionsSigned": True, "wantMessagesSigned": True,
                     "requestedAuthnContext": False},
    }, idp)
    # IdP 메타데이터는 요청 서명을 원한다고 알리지만(WantAuthnRequestsSigned), 이 실습의 Keycloak 클라이언트는
    # 요청 서명 검사를 껐다(saml.client.signature=false). 운영에서는 SP 키·인증서를 두고 요청에도 서명한다.
    merged["security"]["authnRequestsSigned"] = False
    return merged


def saml_request(request) -> dict:
    return {
        "https": "on" if request.is_secure() else "off",
        "http_host": request.get_host(),
        "script_name": request.path,
        "get_data": request.GET.copy(),
        "post_data": request.POST.copy(),
    }


def saml_login(request):
    auth = OneLogin_Saml2_Auth(saml_request(request), saml_settings())
    url = auth.login()
    request.session["saml_request_id"] = auth.get_last_request_id()   # 응답의 InResponseTo와 맞춰 볼 값
    return HttpResponseRedirect(url)


@csrf_exempt          # IdP가 다른 출처에서 자동 POST로 보낸다. 대신 서명·InResponseTo로 검증한다
@require_POST
def saml_acs(request):
    request_id = request.session.pop("saml_request_id", None)
    if request_id is None:
        return JsonResponse({"error": "이 브라우저에서 시작한 로그인이 아니다"}, status=400)
    auth = OneLogin_Saml2_Auth(saml_request(request), saml_settings())
    auth.process_response(request_id=request_id)
    if auth.get_errors() or not auth.is_authenticated():
        return JsonResponse({"error": auth.get_last_error_reason() or "인증 실패"}, status=400)
    issuer = saml_settings()["idp"]["entityId"]
    name_id = auth.get_nameid()
    email = (auth.get_attribute("email") or [""])[0]
    link = SocialAccount.objects.filter(issuer=issuer, subject=name_id).select_related("user").first()
    if link is None:
        user = get_user_model().objects.create_user(username=f"saml_{name_id}"[:150], email=email)
        user.set_unusable_password()
        user.save()
        link = SocialAccount.objects.create(user=user, issuer=issuer, subject=name_id, email=email)
    login(request, link.user, backend="django.contrib.auth.backends.ModelBackend")
    return JsonResponse({"username": link.user.username, "name_id": name_id, "email": email})
