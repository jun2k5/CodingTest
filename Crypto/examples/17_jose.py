"""JWS(HS256)를 직접 만들고 검증하며 alg 허용 목록이 왜 필요한지 보인다. JWE는 dir+A256GCM 형식을 흉내 낸다.
실제 서비스에서는 검증된 JOSE 라이브러리를 쓴다."""
import base64
import hashlib
import hmac
import json
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

SECRET = b"local-test-hs256-secret-32bytes!"  # 시험값


def b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def unb64(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def sign(payload: dict) -> str:
    head = b64(json.dumps({"alg": "HS256", "typ": "JWT"}).encode()) + "." + b64(json.dumps(payload).encode())
    return head + "." + b64(hmac.new(SECRET, head.encode(), hashlib.sha256).digest())


def naive_verify(token: str) -> dict:
    """헤더의 alg를 그대로 믿는 잘못된 검증."""
    h, p, s = token.split(".")
    if json.loads(unb64(h))["alg"] == "none":
        return json.loads(unb64(p))
    if not hmac.compare_digest(unb64(s), hmac.new(SECRET, f"{h}.{p}".encode(), hashlib.sha256).digest()):
        raise ValueError("bad signature")
    return json.loads(unb64(p))


def verify(token: str, allowed=("HS256",)) -> dict:
    h, p, s = token.split(".")
    if json.loads(unb64(h)).get("alg") not in allowed:
        raise ValueError("alg not allowed")
    if not hmac.compare_digest(unb64(s), hmac.new(SECRET, f"{h}.{p}".encode(), hashlib.sha256).digest()):
        raise ValueError("bad signature")
    return json.loads(unb64(p))


def jwe_dir_a256gcm(key: bytes, payload: dict) -> str:
    head = b64(json.dumps({"alg": "dir", "enc": "A256GCM"}).encode())
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, json.dumps(payload).encode(), head.encode())  # 헤더를 AAD로 묶는다
    return ".".join([head, "", b64(iv), b64(ct[:-16]), b64(ct[-16:])])


if __name__ == "__main__":
    t = sign({"sub": "42", "role": "user"})
    print("JWS 부분 수:", len(t.split(".")), "| 검증:", verify(t))
    print("JWS 페이로드는 서명만 있고 누구나 읽힘:", unb64(t.split(".")[1]).decode())
    forged = b64(json.dumps({"alg": "none"}).encode()) + "." + b64(json.dumps({"sub": "42", "role": "admin"}).encode()) + "."
    print("alg=none 위조, 잘못된 검증:", naive_verify(forged))
    try:
        verify(forged)
    except ValueError as e:
        print("alg=none 위조, 허용 목록 검증:", e)
    j = jwe_dir_a256gcm(AESGCM.generate_key(256), {"ssn": "900101-*******"})
    parts = j.split(".")
    print("JWE 부분 수:", len(parts), "| 암호문을 디코드해도 'ssn'이 보이나:", b"ssn" in unb64(parts[3]))
