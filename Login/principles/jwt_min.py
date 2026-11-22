"""05편 원리 구현 — 학습용, 실무 사용 금지. 실무에서는 PyJWT·simplejwt 같은 검증된 라이브러리를 쓴다."""
import base64
import hashlib
import hmac
import json
import time


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def b64url_decode(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def encode_hs256(payload: dict, key: bytes) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    signing_input = f"{b64url(json.dumps(header).encode())}.{b64url(json.dumps(payload).encode())}"
    sig = hmac.new(key, signing_input.encode(), hashlib.sha256).digest()
    return f"{signing_input}.{b64url(sig)}"


def read_without_key(token: str) -> dict:
    """서명은 위변조를 막을 뿐, 내용은 암호화되지 않는다. 키 없이도 읽힌다."""
    return json.loads(b64url_decode(token.split(".")[1]))


def decode_hs256(token: str, key: bytes, now: float | None = None) -> dict | None:
    """알고리즘은 토큰 헤더가 아니라 서버가 정한다. 서명 → 만료 순으로 검사한다."""
    try:
        h, p, s = token.split(".")
        header = json.loads(b64url_decode(h))
    except ValueError:
        return None
    if header.get("alg") != "HS256":                       # 'none'이나 다른 알고리즘은 거부
        return None
    expected = hmac.new(key, f"{h}.{p}".encode(), hashlib.sha256).digest()
    if not hmac.compare_digest(expected, b64url_decode(s)):
        return None
    payload = json.loads(b64url_decode(p))
    if payload.get("exp") is not None and payload["exp"] < (now or time.time()):
        return None
    return payload


def naive_decode(token: str, key: bytes) -> dict | None:
    """나쁜 예: 헤더의 alg를 믿는다. 'none'이면 검사를 건너뛰고, HS256이면 공개키를 HMAC 비밀로 써 버린다."""
    h, p, s = token.split(".")
    alg = json.loads(b64url_decode(h))["alg"]
    if alg == "none":
        return json.loads(b64url_decode(p))
    if alg == "HS256":
        expected = hmac.new(key, f"{h}.{p}".encode(), hashlib.sha256).digest()
        return json.loads(b64url_decode(p)) if hmac.compare_digest(expected, b64url_decode(s)) else None
    return None   # RS256 검증 생략(예시)


def forge(payload: dict, alg: str, key: bytes = b"") -> str:
    """공격 흉내: 원하는 alg로 토큰을 만든다."""
    header = {"alg": alg, "typ": "JWT"}
    signing_input = f"{b64url(json.dumps(header).encode())}.{b64url(json.dumps(payload).encode())}"
    if alg == "none":
        return signing_input + "."
    return f"{signing_input}.{b64url(hmac.new(key, signing_input.encode(), hashlib.sha256).digest())}"
