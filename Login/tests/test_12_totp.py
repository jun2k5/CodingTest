"""12편: TOTP 2단계 인증과 백업 코드."""
import time

import pyotp
import pytest

from principles import totp as pt
from tests.conftest import PASSWORD

RFC = b"12345678901234567890"


def test_hotp_matches_rfc4226_vectors():
    assert [pt.hotp(RFC, c) for c in range(3)] == ["755224", "287082", "359152"]


def test_totp_matches_rfc6238_vectors():
    got = [pt.totp(RFC, now=t, digits=8) for t in (59, 1111111109, 1234567890, 2000000000)]
    assert got == ["94287082", "07081804", "89005924", "69279037"]


def test_same_code_for_whole_30_second_step():
    assert pt.totp(RFC, now=60) == pt.totp(RFC, now=89) != pt.totp(RFC, now=90)


def test_verify_allows_one_step_clock_skew_and_blocks_reuse():
    now = 1_000_000.0
    previous = pt.totp(RFC, now=now - 30)
    used = pt.verify(RFC, previous, now, last_used_step=0)
    assert used == pt.step(now) - 1                            # 30초 전 코드까지 허용
    assert pt.verify(RFC, previous, now, last_used_step=used) is None   # 같은 칸 재사용 거부
    assert pt.verify(RFC, pt.totp(RFC, now=now - 90), now, last_used_step=0) is None


def test_own_totp_matches_pyotp():
    secret = pyotp.random_base32()
    raw = __import__("base64").b32decode(secret)
    assert pt.totp(raw, now=1_700_000_000) == pyotp.TOTP(secret).at(1_700_000_000)


pytestmark_db = pytest.mark.django_db


def post(client, url, **data):
    return client.post(url, data, content_type="application/json")


def enroll(client):
    """alice: 비밀번호 로그인 → 인증 앱 등록 → 첫 코드로 확인. (TOTP, 백업 코드) 반환."""
    post(client, "/session/login/", username="alice", password=PASSWORD)
    uri = post(client, "/2fa/setup/").json()["otpauth_uri"]
    totp = pyotp.parse_uri(uri)
    enroll.used_code = totp.now()
    codes = post(client, "/2fa/confirm/", code=enroll.used_code).json()["backup_codes"]
    client.logout()
    return totp, codes


@pytestmark_db
def test_setup_returns_otpauth_uri(client, alice):
    post(client, "/session/login/", username="alice", password=PASSWORD)
    uri = post(client, "/2fa/setup/").json()["otpauth_uri"]
    assert uri.startswith("otpauth://totp/LoginDemo:alice%40example.com?secret=") and "issuer=LoginDemo" in uri


@pytestmark_db
def test_password_alone_is_not_enough(client, alice):
    enroll(client)
    res = post(client, "/2fa/login/", username="alice", password=PASSWORD)
    assert res.json() == {"otp_required": True} and "_auth_user_id" not in client.session


@pytestmark_db
def test_password_then_totp_logs_in(client, alice):
    totp, _ = enroll(client)
    post(client, "/2fa/login/", username="alice", password=PASSWORD)
    res = post(client, "/2fa/verify/", code=totp.at(time.time() + 30))   # 등록에 쓴 칸 다음 칸(허용 범위 안)
    assert res.json() == {"username": "alice"} and client.session["_auth_user_id"] == str(alice.pk)


@pytestmark_db
def test_same_totp_code_cannot_be_used_twice(client, alice):
    totp, _ = enroll(client)
    code = totp.at(time.time() + 30)
    post(client, "/2fa/login/", username="alice", password=PASSWORD)
    assert post(client, "/2fa/verify/", code=code).status_code == 200
    client.logout()
    post(client, "/2fa/login/", username="alice", password=PASSWORD)
    assert post(client, "/2fa/verify/", code=code).status_code == 400   # 엿본 코드를 바로 써도 실패


@pytestmark_db
def test_enrollment_code_cannot_be_reused_for_login(client, alice):
    enroll(client)
    enrolled_code = enroll.used_code                          # 등록 확인에 쓴 바로 그 코드
    post(client, "/2fa/login/", username="alice", password=PASSWORD)
    assert post(client, "/2fa/verify/", code=enrolled_code).status_code == 400


@pytestmark_db
def test_otp_step_without_password_step_is_rejected(client, alice):
    totp, _ = enroll(client)
    assert post(client, "/2fa/verify/", code=totp.now()).status_code == 400


@pytestmark_db
def test_backup_code_works_once(client, alice):
    _, codes = enroll(client)
    post(client, "/2fa/login/", username="alice", password=PASSWORD)
    assert post(client, "/2fa/backup/", code=codes[0]).status_code == 200
    client.logout()
    post(client, "/2fa/login/", username="alice", password=PASSWORD)
    assert post(client, "/2fa/backup/", code=codes[0]).status_code == 400
