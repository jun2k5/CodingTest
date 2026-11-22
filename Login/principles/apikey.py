"""07편 원리 구현 — 학습용, 실무 사용 금지. 실무 키 관리는 accounts/models.py(ApiKey)처럼 검증된 패턴으로."""
import hashlib
import hmac
import secrets
import time


def generate() -> str:
    return "lk_" + secrets.token_urlsafe(32)      # 256비트 난수: 사전·무차별 대입이 의미 없다


def store_form(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()   # DB 유출에도 원문이 남지 않게 해시만 저장


def sign_request(secret: bytes, method: str, path: str, body: bytes, ts: int) -> str:
    """키를 보내지 않고 요청에 서명한다(웹훅·서버 간 호출). 키 자체는 네트워크에 실리지 않는다."""
    message = f"{ts}.{method}.{path}.".encode() + body
    return hmac.new(secret, message, hashlib.sha256).hexdigest()


def verify_request(secret: bytes, method: str, path: str, body: bytes, ts: int, signature: str,
                   now: int | None = None, tolerance: int = 300) -> bool:
    now = now or int(time.time())
    if abs(now - ts) > tolerance:                 # 오래된 요청을 다시 보내는 재전송 공격 차단
        return False
    return hmac.compare_digest(sign_request(secret, method, path, body, ts), signature)
