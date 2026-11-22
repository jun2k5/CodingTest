"""03편: 세션과 쿠키."""
import time

import pytest
from django.contrib.sessions.models import Session

from principles import session as ps
from tests.conftest import session_login


def test_session_id_is_random_and_data_stays_on_server():
    store = ps.SessionStore()
    a, b = store.create({"user": "alice"}), store.create({"user": "alice"})
    assert a != b and len(a) >= 43 and store.get(a) == {"user": "alice"}


def test_expired_session_is_gone():
    store = ps.SessionStore(ttl=-1)
    assert store.get(store.create({"user": "alice"})) is None


def test_signed_cookie_is_readable_but_not_editable():
    key = b"k" * 32
    value = ps.sign({"user": "alice", "role": "user"}, key)
    body, _, mac = value.rpartition(".")
    forged = ps.sign({"user": "alice", "role": "admin"}, b"wrong key")
    tampered = forged.rpartition(".")[0] + "." + mac
    assert ps.unsign(value, key) == {"user": "alice", "role": "user"}
    assert ps.unsign(tampered, key) is None


@pytest.mark.django_db
def test_login_sets_session_cookie_with_attributes(csrf_client, alice):
    res = session_login(csrf_client)
    cookie = res.cookies["sessionid"]
    assert res.status_code == 200
    assert cookie["httponly"] and cookie["samesite"] == "Lax" and cookie["max-age"] == 7200


@pytest.mark.django_db
def test_cookie_holds_only_key_and_data_is_in_db(csrf_client, alice):
    res = session_login(csrf_client)
    key = res.cookies["sessionid"].value
    data = Session.objects.get(session_key=key).get_decoded()
    assert data["_auth_user_id"] == str(alice.pk) and "alice" not in key


@pytest.mark.django_db
def test_browser_sends_cookie_automatically(csrf_client, alice):
    session_login(csrf_client)
    assert csrf_client.get("/session/me/").json() == {"username": "alice"}


@pytest.mark.django_db
def test_password_change_invalidates_existing_sessions(csrf_client, alice):
    session_login(csrf_client)
    alice.set_password("new password 2026")
    alice.save()
    assert csrf_client.get("/session/me/").status_code == 401   # 세션의 비밀번호 해시 지문이 달라졌다


@pytest.mark.django_db
def test_signed_cookie_backend_puts_data_in_cookie(csrf_client, alice, settings):
    settings.SESSION_ENGINE = "django.contrib.sessions.backends.signed_cookies"
    res = session_login(csrf_client)
    value = res.cookies["sessionid"].value
    assert Session.objects.count() == 0 and value.count(":") >= 2   # 데이터:타임스탬프:서명
