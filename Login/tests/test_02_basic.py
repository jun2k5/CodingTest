"""02편: HTTP Basic 인증."""
import base64

import pytest

from principles import basic

URL = "/basic/me/"


def test_header_is_only_base64_not_encryption():
    header = basic.make_header("alice", "s3cret")
    assert base64.b64decode(header.split()[1]).decode() == "alice:s3cret"   # 누구나 되돌릴 수 있다


def test_password_may_contain_colon():
    assert basic.parse_header(basic.make_header("alice", "a:b:c")) == ("alice", "a:b:c")


def test_malformed_header_is_rejected():
    assert basic.parse_header("Basic !!!") is None and basic.parse_header("Bearer abc") is None


@pytest.mark.django_db
def test_no_credentials_returns_401_with_challenge(client):
    res = client.get(URL)
    assert res.status_code == 401 and res["WWW-Authenticate"].startswith("Basic")


@pytest.mark.django_db
def test_correct_credentials_return_200(client, alice):
    res = client.get(URL, HTTP_AUTHORIZATION=basic.make_header("alice", "correct horse battery staple"))
    assert res.status_code == 200 and res.json() == {"username": "alice"}


@pytest.mark.django_db
def test_wrong_password_returns_401(client, alice):
    assert client.get(URL, HTTP_AUTHORIZATION=basic.make_header("alice", "nope")).status_code == 401


@pytest.mark.django_db
def test_every_request_must_carry_credentials(client, alice):
    client.get(URL, HTTP_AUTHORIZATION=basic.make_header("alice", "correct horse battery staple"))
    assert client.get(URL).status_code == 401   # 서버는 아무것도 기억하지 않는다
