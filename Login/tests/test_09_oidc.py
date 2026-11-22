"""09편: OIDC 소셜 로그인(Authlib + 로컬 Keycloak)."""
from urllib.parse import parse_qs, urlparse

import jwt
import pytest
import requests

from accounts.models import SocialAccount
from principles import oauth
from tests.conftest import keycloak_login

pytestmark = pytest.mark.django_db
ISS = "http://127.0.0.1:18080/realms/demo"


def oidc_login(client, tamper_state=False):
    start = client.get("/oidc/login/")
    back = urlparse(keycloak_login(start["Location"]))
    query = back.query.replace("state=", "state=x") if tamper_state else back.query
    return client.get(f"{back.path}?{query}")


def test_login_redirect_carries_state_nonce_and_pkce(client):
    q = {k: v[0] for k, v in parse_qs(urlparse(client.get("/oidc/login/")["Location"]).query).items()}
    assert {"state", "nonce", "code_challenge"} <= set(q) and q["code_challenge_method"] == "S256"
    assert "openid" in q["scope"].split()


def test_first_login_creates_user_linked_by_issuer_and_sub(client):
    res = oidc_login(client)
    body = res.json()
    link = SocialAccount.objects.get()
    assert res.status_code == 200 and body["email"] == "alice@example.com"
    assert (link.issuer, link.subject) == (ISS, body["sub"])
    assert not link.user.has_usable_password()
    assert client.session["_auth_user_id"] == str(link.user.pk)   # 이후는 03편의 세션 로그인과 같다


def test_second_login_reuses_same_user(client, django_user_model):
    oidc_login(client)
    oidc_login(client)
    assert django_user_model.objects.count() == 1 and SocialAccount.objects.count() == 1


def test_existing_local_account_with_same_email_is_not_auto_linked(client, alice):
    res = oidc_login(client)
    assert res.status_code == 409 and SocialAccount.objects.count() == 0


def test_tampered_state_is_rejected(client):
    res = oidc_login(client, tamper_state=True)
    assert res.status_code == 400 and res.json()["error"] == "mismatching_state"


def raw_id_token(kc) -> str:
    state = "s"
    verifier, challenge = oauth.pkce_pair()
    code = parse_qs(urlparse(keycloak_login(oauth.authorize_url(kc, state, challenge))).query)["code"][0]
    return oauth.exchange_code(kc, code, verifier).json()["id_token"]


def test_id_token_is_verified_with_published_jwks(kc):
    meta = requests.get(f"{ISS}/.well-known/openid-configuration", timeout=10).json()
    token = raw_id_token(kc)
    key = jwt.PyJWKClient(meta["jwks_uri"]).get_signing_key_from_jwt(token)
    claims = jwt.decode(token, key.key, algorithms=["RS256"], audience="login-demo", issuer=ISS)
    assert claims["preferred_username"] == "alice" and claims["email_verified"] is True
    with pytest.raises(jwt.InvalidAudienceError):
        jwt.decode(token, key.key, algorithms=["RS256"], audience="some-other-client", issuer=ISS)
