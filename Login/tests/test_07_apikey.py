"""07편: API 키."""
import pytest
from rest_framework.test import APIClient

from accounts.models import ApiKey
from principles import apikey as ak

URL = "/apikey/me/"


def test_generated_keys_are_unique_and_stored_as_hash():
    a, b = ak.generate(), ak.generate()
    assert a != b and a.startswith("lk_") and a not in ak.store_form(a)


def test_signed_request_verifies_and_rejects_tampering():
    secret, body = b"shared-secret", b'{"amount": 100}'
    sig = ak.sign_request(secret, "POST", "/hooks/pay", body, ts=1_000)
    assert ak.verify_request(secret, "POST", "/hooks/pay", body, 1_000, sig, now=1_010)
    assert not ak.verify_request(secret, "POST", "/hooks/pay", b'{"amount": 999}', 1_000, sig, now=1_010)


def test_signed_request_rejects_replay_after_window():
    secret, body = b"shared-secret", b"{}"
    sig = ak.sign_request(secret, "POST", "/hooks/pay", body, ts=1_000)
    assert not ak.verify_request(secret, "POST", "/hooks/pay", body, 1_000, sig, now=1_000 + 301)


@pytest.mark.django_db
def test_raw_key_is_shown_once_and_never_stored(alice):
    key, raw = ApiKey.issue(alice, "배치 서버")
    stored = [str(v) for v in ApiKey.objects.filter(pk=key.pk).values().first().values()]
    assert raw.startswith(f"lk_{key.lookup}_") and all(raw not in v for v in stored)


@pytest.mark.django_db
def test_valid_key_authenticates_and_records_last_use(alice):
    key, raw = ApiKey.issue(alice, "배치 서버")
    res = APIClient().get(URL, HTTP_AUTHORIZATION=f"Api-Key {raw}")
    key.refresh_from_db()
    assert res.json() == {"username": "alice", "key": "배치 서버"} and key.last_used_at is not None


@pytest.mark.django_db
def test_wrong_secret_with_valid_lookup_is_rejected(alice):
    key, raw = ApiKey.issue(alice, "배치 서버")
    forged = raw[:-4] + "AAAA"
    assert APIClient().get(URL, HTTP_AUTHORIZATION=f"Api-Key {forged}").status_code == 401


@pytest.mark.django_db
def test_missing_key_returns_401_with_scheme(alice):
    res = APIClient().get(URL)
    assert res.status_code == 401 and res["WWW-Authenticate"] == "Api-Key"


@pytest.mark.django_db
def test_rotation_keeps_both_keys_until_old_is_revoked(alice):
    from django.utils import timezone

    old, old_raw = ApiKey.issue(alice, "v1")
    new, new_raw = ApiKey.issue(alice, "v2")             # 새 키를 배포하는 동안 둘 다 유효
    c = APIClient()
    assert c.get(URL, HTTP_AUTHORIZATION=f"Api-Key {old_raw}").status_code == 200
    old.revoked_at = timezone.now()
    old.save()
    assert c.get(URL, HTTP_AUTHORIZATION=f"Api-Key {old_raw}").status_code == 401
    assert c.get(URL, HTTP_AUTHORIZATION=f"Api-Key {new_raw}").status_code == 200
