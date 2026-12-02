"""비밀번호 해시(PBKDF2·scrypt·Argon2id)와 키 파생(HKDF)의 차이를 보인다. 비밀번호는 시험값이다."""
import hashlib
import hmac
import os
import time

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.argon2 import Argon2id
from cryptography.hazmat.primitives.kdf.hkdf import HKDF


def timed(fn) -> tuple[bytes, float]:
    t = time.perf_counter()
    out = fn()
    return out, (time.perf_counter() - t) * 1000


def store(password: str) -> str:
    """Argon2id PHC 문자열. 파라미터는 OWASP 최소값(m=19MiB, t=2, p=1)."""
    kdf = Argon2id(salt=os.urandom(16), length=32, iterations=2, lanes=1, memory_cost=19 * 1024)
    return kdf.derive_phc_encoded(password.encode())


def check(password: str, phc: str) -> bool:
    try:
        Argon2id.verify_phc_encoded(password.encode(), phc)
        return True
    except Exception:
        return False


if __name__ == "__main__":
    pw, salt = b"correct horse 2026", bytes(16)
    print("# 실행마다 다름(시간)")
    rows = [("SHA-256 1회", lambda: hashlib.sha256(salt + pw).digest()),
            ("PBKDF2-SHA256 600,000회", lambda: hashlib.pbkdf2_hmac("sha256", pw, salt, 600_000)),
            ("scrypt N=2^17 r=8 p=1", lambda: hashlib.scrypt(pw, salt=salt, n=2**17, r=8, p=1, maxmem=256 * 1024 * 1024)),
            ("Argon2id m=19MiB t=2 p=1", lambda: Argon2id(salt=salt, length=32, iterations=2, lanes=1, memory_cost=19 * 1024).derive(pw))]
    for name, fn in rows:
        _, ms = timed(fn)
        print(f"{name:26s} {ms:9.2f} ms")
    phc = store("correct horse 2026")
    print("저장 형식 앞부분:", phc.split("$")[1], phc.split("$")[3])
    print("맞는 비밀번호:", check("correct horse 2026", phc), "| 틀린 비밀번호:", check("correct horse 2027", phc))

    master = os.urandom(32)  # 이미 무작위인 키라면 느린 KDF가 아니라 HKDF로 용도별 키를 나눈다
    k1 = HKDF(hashes.SHA256(), 32, salt=None, info=b"db-column-v1").derive(master)
    k2 = HKDF(hashes.SHA256(), 32, salt=None, info=b"blind-index-v1").derive(master)
    print("HKDF info가 다르면 다른 키:", not hmac.compare_digest(k1, k2))
