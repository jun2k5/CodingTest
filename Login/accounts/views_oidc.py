"""09편 실제 구현: Authlib(Django 통합)로 OIDC 로그인. state·nonce·PKCE·ID 토큰 서명 검증을 Authlib가 처리한다."""
from authlib.integrations.django_client import OAuth, OAuthError
from django.conf import settings
from django.contrib.auth import get_user_model, login
from django.db import transaction
from django.http import JsonResponse

from .models import SocialAccount

kc = settings.KEYCLOAK
oauth = OAuth()
oauth.register(
    name="keycloak",
    client_id=kc["CLIENT_ID"],
    client_secret=kc["CLIENT_SECRET"],
    server_metadata_url=f"{kc['BASE']}/realms/{kc['REALM']}/.well-known/openid-configuration",
    client_kwargs={"scope": "openid email profile", "code_challenge_method": "S256"},
)


def oidc_login(request):
    return oauth.keycloak.authorize_redirect(request, kc["REDIRECT_URI"])


class LinkRequired(Exception):
    pass


@transaction.atomic
def user_for(claims: dict):
    """이미 연결된 계정이면 그 사용자. 처음이면 새 사용자를 만든다.

    같은 이메일의 기존 로컬 계정에는 자동으로 붙이지 않는다(계정 탈취 경로가 된다).
    """
    link = SocialAccount.objects.filter(issuer=claims["iss"], subject=claims["sub"]).select_related("user").first()
    if link:
        return link.user
    User = get_user_model()
    email = claims.get("email", "")
    if email and User.objects.filter(email__iexact=email).exists():
        raise LinkRequired(email)
    user = User.objects.create_user(username=f"oidc_{claims['sub'][:20]}", email=email)
    user.set_unusable_password()                   # 이 사용자는 비밀번호로 로그인하지 않는다
    user.save()
    SocialAccount.objects.create(user=user, issuer=claims["iss"], subject=claims["sub"], email=email)
    return user


def oidc_callback(request):
    try:
        token = oauth.keycloak.authorize_access_token(request)   # state 확인 → code 교환(PKCE) → ID 토큰 검증
    except OAuthError as e:
        return JsonResponse({"error": e.error}, status=400)
    claims = token["userinfo"]                                    # 서명·iss·aud·exp·nonce를 검증한 ID 토큰 클레임
    try:
        user = user_for(claims)
    except LinkRequired:
        return JsonResponse({"error": "같은 이메일의 계정이 있다. 기존 방식으로 로그인한 뒤 연결한다"}, status=409)
    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    return JsonResponse({"username": user.username, "sub": claims["sub"], "email": claims.get("email")})
