"""04편: CSRF, 세션 고정, 로그아웃."""
import pytest
from django.test import Client

from principles import session as ps
from tests.conftest import PASSWORD, session_login


def test_naive_login_keeps_attacker_planted_id():
    store = ps.SessionStore()
    planted = "attacker-chosen-id"
    assert ps.naive_login(store, planted, "alice") == planted          # 공격자가 아는 id로 로그인됐다
    assert store.get(planted) == {"user": "alice"}


def test_safe_login_rotates_id():
    store = ps.SessionStore()
    planted = store.create({})
    new = ps.safe_login(store, planted, "alice")
    assert new != planted and store.get(planted) is None


def test_csrf_token_must_match_session():
    session = {}
    token = ps.issue_csrf_token(session)
    assert ps.check_csrf(session, token)
    assert not ps.check_csrf(session, None) and not ps.check_csrf(session, "guess")


@pytest.mark.django_db
def test_post_without_csrf_token_is_rejected(csrf_client, alice):
    csrf_client.get("/session/csrf/")
    res = csrf_client.post("/session/login/", {"username": "alice", "password": PASSWORD},
                           content_type="application/json")
    assert res.status_code == 403


@pytest.mark.django_db
def test_forged_request_from_other_site_is_rejected(csrf_client, alice):
    session_login(csrf_client)
    # 다른 사이트의 폼: 브라우저가 쿠키는 붙이지만, 그 사이트는 csrftoken 값을 읽을 수 없다
    res = csrf_client.post("/session/logout/", HTTP_X_CSRFTOKEN="not-the-token")
    assert res.status_code == 403


@pytest.mark.django_db
def test_django_login_cycles_session_key(csrf_client, alice):
    s = csrf_client.session
    s["cart"] = [1, 2]                                   # 로그인 전 익명 세션(장바구니)
    s.save()
    csrf_client.cookies["sessionid"] = s.session_key
    before = s.session_key
    res = session_login(csrf_client)
    after = res.cookies["sessionid"].value
    assert before and after != before                    # id는 새로 발급됐고
    assert csrf_client.session["cart"] == [1, 2]         # 데이터는 그대로 옮겨졌다


@pytest.mark.django_db
def test_logout_requires_post(csrf_client, alice):
    session_login(csrf_client)
    assert csrf_client.get("/session/logout/").status_code == 405   # <img src=".../logout">로 끊을 수 없다


@pytest.mark.django_db
def test_old_cookie_is_useless_after_logout(csrf_client, alice):
    old = session_login(csrf_client).cookies["sessionid"].value
    token = csrf_client.cookies["csrftoken"].value
    csrf_client.post("/session/logout/", HTTP_X_CSRFTOKEN=token)
    replay = Client()
    replay.cookies["sessionid"] = old                                   # 탈취해 둔 쿠키로 다시 시도
    assert replay.get("/session/me/").status_code == 401


@pytest.mark.django_db
def test_signed_cookie_session_survives_logout_replay(csrf_client, alice, settings):
    settings.SESSION_ENGINE = "django.contrib.sessions.backends.signed_cookies"
    old = session_login(csrf_client).cookies["sessionid"].value
    token = csrf_client.cookies["csrftoken"].value
    csrf_client.post("/session/logout/", HTTP_X_CSRFTOKEN=token)
    replay = Client()
    replay.cookies["sessionid"] = old
    assert replay.get("/session/me/").status_code == 200   # 서버에 지울 데이터가 없어 옛 쿠키가 그대로 통한다
