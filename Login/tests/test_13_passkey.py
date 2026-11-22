"""13편: 패스키(WebAuthn). 브라우저·기기 대신 소프트웨어 인증기로 서버 검증을 확인한다."""
import pytest

from accounts.models import Passkey
from principles.soft_authenticator import SoftAuthenticator
from tests.conftest import PASSWORD

pytestmark = pytest.mark.django_db
ORIGIN = "http://localhost:8000"


def post(client, url, data=None):
    return client.post(url, data or {}, content_type="application/json")


def register(client, device):
    post(client, "/session/login/", {"username": "alice", "password": PASSWORD})
    options = post(client, "/passkey/register/options/").json()
    res = post(client, "/passkey/register/verify/", device.create(options, ORIGIN))
    client.logout()
    return res


def login(client, device, origin=ORIGIN, **kw):
    options = post(client, "/passkey/login/options/").json()
    return post(client, "/passkey/login/verify/", device.get(options, origin, **kw))


def test_registration_stores_only_public_key(client, alice):
    device = SoftAuthenticator()
    assert register(client, device).json() == {"ok": True}
    key = Passkey.objects.get()
    assert key.user == alice and bytes(key.public_key)[:1] == b"\xa5"   # COSE 공개키(CBOR 맵). 개인키는 서버에 없다


def test_passkey_login_without_password(client, alice):
    device = SoftAuthenticator()
    register(client, device)
    res = login(client, device)
    assert res.json() == {"username": "alice"} and client.session["_auth_user_id"] == str(alice.pk)


def test_phishing_origin_is_rejected(client, alice):
    device = SoftAuthenticator()
    register(client, device)
    # 사용자가 가짜 사이트에 접속했다면 브라우저가 clientData에 그 주소를 넣는다
    res = login(client, device, origin="https://login-demo.evil.example")
    assert res.status_code == 400 and "origin" in res.json()["error"].lower()


def test_assertion_for_other_rp_is_rejected(client, alice):
    device = SoftAuthenticator()
    register(client, device)
    res = login(client, device, rp_id="evil.example")
    assert res.status_code == 400


def test_captured_assertion_cannot_be_replayed(client, alice):
    device = SoftAuthenticator()
    register(client, device)
    options = post(client, "/passkey/login/options/").json()
    assertion = device.get(options, ORIGIN)
    assert post(client, "/passkey/login/verify/", assertion).status_code == 200
    assert post(client, "/passkey/login/verify/", assertion).status_code == 400   # challenge는 한 번만


def test_cloned_authenticator_is_detected_by_sign_count(client, alice):
    device = SoftAuthenticator()
    register(client, device)
    assert login(client, device, counter_override=5).status_code == 200
    assert login(client, device, counter_override=3).status_code == 400          # 카운터가 뒤로 갔다
