"""01편: 비밀번호 저장."""
import pytest
from django.contrib.auth import authenticate
from django.contrib.auth.hashers import identify_hasher, make_password

from principles import password as pw


def test_unsalted_hash_is_same_for_same_password():
    assert pw.sha256_unsalted("123456") == pw.sha256_unsalted("123456")   # 사용자 둘이 같은 해시를 가진다


def test_salt_makes_same_password_hash_differently():
    assert pw.sha256_salted("123456") != pw.sha256_salted("123456")


def test_pbkdf2_verify_roundtrip():
    encoded = pw.pbkdf2_hash("correct horse", iterations=10_000)
    assert pw.pbkdf2_verify("correct horse", encoded)
    assert not pw.pbkdf2_verify("correct hors", encoded)


def test_encoded_hash_keeps_algorithm_and_cost():
    encoded = pw.pbkdf2_hash("x", iterations=10_000)
    algorithm, iterations, salt, digest = encoded.split("$")
    assert (algorithm, iterations) == ("pbkdf2_sha256", "10000")
    assert pw.needs_upgrade(encoded) and not pw.needs_upgrade(pw.pbkdf2_hash("x"))


@pytest.mark.django_db
def test_django_hashes_new_password_with_argon2(alice):
    assert identify_hasher(alice.password).algorithm == "argon2"


@pytest.mark.django_db
def test_django_upgrades_old_hash_on_successful_login(django_user_model):
    user = django_user_model.objects.create(username="bob")
    user.password = make_password("old-password", hasher="pbkdf2_sha256")   # 예전 방식으로 저장된 사용자
    user.save()
    assert authenticate(username="bob", password="old-password") is not None
    user.refresh_from_db()
    assert identify_hasher(user.password).algorithm == "argon2"            # 로그인 성공 순간 다시 해시됐다


@pytest.mark.django_db
def test_wrong_password_and_unknown_user_look_the_same(alice):
    assert authenticate(username="alice", password="wrong") is None
    assert authenticate(username="nobody", password="wrong") is None      # 어느 쪽이 틀렸는지 알려 주지 않는다
