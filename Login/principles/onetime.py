"""11편 원리 구현 — 학습용, 실무 사용 금지. 실무 구현은 accounts/models.py(LoginToken) 참고.

일회용 로그인 수단 두 가지: 긴 난수 링크 토큰과 짧은 숫자 코드.
"""
import hashlib
import hmac
import secrets
import time


def new_link_token() -> str:
    return secrets.token_urlsafe(32)                 # 256비트: 추측 불가 → 시도 횟수 제한이 없어도 된다


def new_otp() -> str:
    return f"{secrets.randbelow(10**6):06d}"          # 100만 가지뿐 → 시도 횟수를 반드시 제한해야 한다


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


class OneTimeStore:
    def __init__(self, ttl: int, max_attempts: int | None = None):
        self.ttl, self.max_attempts, self.items = ttl, max_attempts, {}

    def issue(self, user: str, value: str) -> None:
        # 사용자당 하나만 유효: 새로 발급하면 이전 것은 사라진다
        self.items[user] = {"hash": digest(value), "exp": time.time() + self.ttl, "used": False, "tries": 0}

    def verify(self, user: str, value: str) -> bool:
        item = self.items.get(user)
        if item is None or item["used"] or item["exp"] < time.time():
            return False
        if self.max_attempts is not None and item["tries"] >= self.max_attempts:
            return False
        item["tries"] += 1
        if not hmac.compare_digest(item["hash"], digest(value)):
            return False
        item["used"] = True                           # 성공하는 순간 소모
        return True
