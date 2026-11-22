"""11편: 매직 링크와 이메일 OTP."""
import re
import time

import pytest
from django.core import mail
from django.utils import timezone

from accounts.models import LoginToken
from principles import onetime as ot


def test_link_token_is_long_and_otp_is_short():
    assert len(ot.new_link_token()) >= 43 and re.fullmatch(r"\d{6}", ot.new_otp())


def test_one_time_value_cannot_be_reused():
    store = ot.OneTimeStore(ttl=60)
    store.issue("alice", "abc")
    assert store.verify("alice", "abc") and not store.verify("alice", "abc")


def test_expired_value_is_rejected():
    store = ot.OneTimeStore(ttl=-1)
    store.issue("alice", "abc")
    assert not store.verify("alice", "abc")


def test_otp_locks_after_max_attempts_even_with_right_code():
    store = ot.OneTimeStore(ttl=60, max_attempts=5)
    store.issue("alice", "123456")
    for _ in range(5):
        store.verify("alice", "000000")
    assert not store.verify("alice", "123456")      # 100만 가지를 대입할 기회를 주지 않는다


pytestmark_db = pytest.mark.django_db


def last_link_token() -> str:
    return re.search(r"token=([\w-]+)", mail.outbox[-1].body).group(1)


@pytestmark_db
def test_unknown_email_gets_same_answer_and_no_mail(client, alice):
    a = client.post("/magic/request/", {"email": "nobody@example.com"}, content_type="application/json")
    b = client.post("/magic/request/", {"email": "alice@example.com"}, content_type="application/json")
    assert a.json() == b.json() and len(mail.outbox) == 1


@pytestmark_db
def test_db_keeps_only_hash_of_link_token(client, alice):
    client.post("/magic/request/", {"email": "alice@example.com"}, content_type="application/json")
    raw = last_link_token()
    assert LoginToken.objects.get().token_hash != raw and raw not in LoginToken.objects.get().token_hash


@pytestmark_db
def test_opening_link_does_not_consume_but_post_does(client, alice):
    client.post("/magic/request/", {"email": "alice@example.com"}, content_type="application/json")
    raw = last_link_token()
    assert client.get(f"/magic/verify/?token={raw}").status_code == 200      # 메일 스캐너가 열어도 남아 있다
    assert client.get(f"/magic/verify/?token={raw}").status_code == 200
    res = client.post("/magic/confirm/", {"token": raw}, content_type="application/json")
    assert res.json() == {"username": "alice"} and client.session["_auth_user_id"] == str(alice.pk)
    assert client.post("/magic/confirm/", {"token": raw}, content_type="application/json").status_code == 400


@pytestmark_db
def test_expired_link_is_rejected(client, alice):
    client.post("/magic/request/", {"email": "alice@example.com"}, content_type="application/json")
    LoginToken.objects.update(expires_at=timezone.now() - timezone.timedelta(seconds=1))
    assert client.post("/magic/confirm/", {"token": last_link_token()}, content_type="application/json").status_code == 400


@pytestmark_db
def test_new_request_invalidates_previous_link(client, alice):
    client.post("/magic/request/", {"email": "alice@example.com"}, content_type="application/json")
    first = last_link_token()
    client.post("/magic/request/", {"email": "alice@example.com"}, content_type="application/json")
    assert client.post("/magic/confirm/", {"token": first}, content_type="application/json").status_code == 400


@pytestmark_db
def test_link_confirm_requires_csrf_token(csrf_client, alice):
    csrf_client.get("/session/csrf/")
    token = csrf_client.cookies["csrftoken"].value
    csrf_client.post("/magic/request/", {"email": "alice@example.com"}, content_type="application/json",
                     HTTP_X_CSRFTOKEN=token)
    res = csrf_client.post("/magic/confirm/", {"token": last_link_token()}, content_type="application/json")
    assert res.status_code == 403                    # 다른 사이트가 공격자 토큰으로 로그인시키는 것(로그인 CSRF) 차단


def otp_code() -> str:
    return re.search(r"(\d{6})", mail.outbox[-1].body).group(1)


@pytestmark_db
def test_email_otp_logs_in(client, alice):
    client.post("/otp/request/", {"email": "alice@example.com"}, content_type="application/json")
    res = client.post("/otp/verify/", {"email": "alice@example.com", "code": otp_code()}, content_type="application/json")
    assert res.json() == {"username": "alice"}


@pytestmark_db
def test_email_otp_locks_after_five_wrong_codes(client, alice):
    client.post("/otp/request/", {"email": "alice@example.com"}, content_type="application/json")
    code = otp_code()
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(5):
        client.post("/otp/verify/", {"email": "alice@example.com", "code": wrong}, content_type="application/json")
    res = client.post("/otp/verify/", {"email": "alice@example.com", "code": code}, content_type="application/json")
    assert res.status_code == 400
