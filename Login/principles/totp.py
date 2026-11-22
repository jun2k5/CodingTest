"""12편 원리 구현 — 학습용, 실무 사용 금지. 실무에서는 pyotp 같은 검증된 구현을 쓴다.

HOTP(RFC 4226): HMAC(비밀, 카운터)에서 숫자 몇 자리를 뽑는다.
TOTP(RFC 6238): 카운터 대신 '현재 시각 // 30초'를 쓴다.
"""
import hashlib
import hmac
import struct
import time


def hotp(secret: bytes, counter: int, digits: int = 6, algo=hashlib.sha1) -> str:
    mac = hmac.new(secret, struct.pack(">Q", counter), algo).digest()
    offset = mac[-1] & 0x0F                                   # 동적 절단: 마지막 4비트가 위치를 정한다
    code = struct.unpack(">I", mac[offset:offset + 4])[0] & 0x7FFFFFFF
    return str(code % 10**digits).zfill(digits)


def step(now: float, period: int = 30) -> int:
    return int(now // period)


def totp(secret: bytes, now: float | None = None, digits: int = 6, period: int = 30, algo=hashlib.sha1) -> str:
    return hotp(secret, step(time.time() if now is None else now, period), digits, algo)


def verify(secret: bytes, code: str, now: float, last_used_step: int, window: int = 1) -> int | None:
    """앞뒤 window칸(시계 오차)까지 허용. 이미 쓴 칸 이하는 거부(재사용 방지). 맞으면 그 칸 번호."""
    current = step(now)
    for s in range(current - window, current + window + 1):
        if s > last_used_step and hmac.compare_digest(hotp(secret, s), code):
            return s
    return None
