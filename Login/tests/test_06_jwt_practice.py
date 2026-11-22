"""06편: simplejwt로 본 JWT 실무 - access/refresh, 회전, 블랙리스트, 로그아웃의 한계."""
from datetime import timedelta

import jwt
import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from tests.conftest import PASSWORD

pytestmark = pytest.mark.django_db


@pytest.fixture
def api():
    return APIClient()


def obtain(api):
    return api.post("/jwt/token/", {"username": "alice", "password": PASSWORD}, format="json").json()


def me(api, access):
    return api.get("/jwt/me/", HTTP_AUTHORIZATION=f"Bearer {access}")


def test_obtain_pair_and_call_api(api, alice):
    tokens = obtain(api)
    assert set(tokens) == {"access", "refresh"}
    assert me(api, tokens["access"]).json() == {"username": "alice"}
    assert api.get("/jwt/me/").status_code == 401


def test_access_token_claims_have_no_secret(api, alice):
    claims = jwt.decode(obtain(api)["access"], options={"verify_signature": False})
    assert {"token_type", "exp", "iat", "jti", "user_id"} <= set(claims)
    assert claims["token_type"] == "access" and claims["exp"] - claims["iat"] == 300


def test_expired_access_token_is_rejected(api, alice):
    token = AccessToken.for_user(alice)
    token.set_exp(lifetime=-timedelta(seconds=1))
    assert me(api, str(token)).status_code == 401


def test_refresh_rotates_and_old_refresh_is_blacklisted(api, alice):
    old = obtain(api)["refresh"]
    res = api.post("/jwt/refresh/", {"refresh": old}, format="json")
    assert res.status_code == 200 and res.json()["refresh"] != old
    assert api.post("/jwt/refresh/", {"refresh": old}, format="json").status_code == 401   # 재사용 거부


def test_logout_blacklists_refresh_but_access_still_works(api, alice):
    tokens = obtain(api)
    assert api.post("/jwt/logout/", {"refresh": tokens["refresh"]}, format="json").status_code == 200
    assert api.post("/jwt/refresh/", {"refresh": tokens["refresh"]}, format="json").status_code == 401
    assert me(api, tokens["access"]).status_code == 200   # access는 만료(5분)까지 살아 있다


def test_password_change_does_not_revoke_access(api, alice):
    access = obtain(api)["access"]
    alice.set_password("new password 2026")
    alice.save()
    assert me(api, access).status_code == 200            # 세션(03편)과 다르다
