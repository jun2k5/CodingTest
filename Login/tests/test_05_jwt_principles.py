"""05편: JWT 원리."""
import time

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from principles import jwt_min as j

KEY = b"server-side-secret-at-least-32-bytes!!"


@pytest.fixture(scope="module")
def rsa_keys():
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_pem = private.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    return private, public_pem


def test_payload_is_readable_without_key():
    token = j.encode_hs256({"sub": "7", "role": "user"}, KEY)
    assert j.read_without_key(token) == {"sub": "7", "role": "user"}


def test_own_encoding_matches_pyjwt():
    token = j.encode_hs256({"sub": "7"}, KEY)
    assert jwt.decode(token, KEY, algorithms=["HS256"]) == {"sub": "7"}


def test_tampered_payload_fails_signature():
    token = j.encode_hs256({"sub": "7", "role": "user"}, KEY)
    h, _, s = token.split(".")
    evil = j.b64url(b'{"sub": "7", "role": "admin"}')
    assert j.decode_hs256(f"{h}.{evil}.{s}", KEY) is None


def test_expired_token_is_rejected():
    token = j.encode_hs256({"sub": "7", "exp": time.time() - 1}, KEY)
    assert j.decode_hs256(token, KEY) is None


def test_alg_none_accepted_by_naive_verifier_only():
    forged = j.forge({"sub": "1", "role": "admin"}, "none")
    assert j.naive_decode(forged, KEY) == {"sub": "1", "role": "admin"}
    assert j.decode_hs256(forged, KEY) is None
    with pytest.raises(jwt.InvalidTokenError):
        jwt.decode(forged, KEY, algorithms=["HS256"])


def test_algorithm_confusion_with_public_key(rsa_keys):
    _, public_pem = rsa_keys
    # 공개키는 누구나 안다. 공격자가 그 공개키를 HMAC 비밀로 써서 HS256 토큰을 만든다
    forged = j.forge({"sub": "1", "role": "admin"}, "HS256", key=public_pem)
    assert j.naive_decode(forged, public_pem) == {"sub": "1", "role": "admin"}   # 헤더 alg를 믿으면 통과
    with pytest.raises(jwt.InvalidTokenError):
        jwt.decode(forged, public_pem, algorithms=["RS256"])                    # 서버가 RS256만 허용하면 거부


def test_rs256_signed_with_private_verified_with_public(rsa_keys):
    private, public_pem = rsa_keys
    token = jwt.encode({"sub": "7", "iss": "https://auth.example", "aud": "shop-api"}, private, algorithm="RS256")
    claims = jwt.decode(token, public_pem, algorithms=["RS256"], audience="shop-api", issuer="https://auth.example")
    assert claims["sub"] == "7"
    with pytest.raises(jwt.InvalidAudienceError):
        jwt.decode(token, public_pem, algorithms=["RS256"], audience="other-api")


def test_pyjwt_refuses_pem_key_as_hmac_secret(rsa_keys):
    _, public_pem = rsa_keys
    forged = j.forge({"sub": "1"}, "HS256", key=public_pem)
    with pytest.raises(jwt.InvalidKeyError):
        jwt.decode(forged, public_pem, algorithms=["HS256"])   # 설정 실수로 HS256을 허용해도 한 번 더 막는다
