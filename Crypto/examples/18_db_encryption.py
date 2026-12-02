"""SQLite 컬럼 암호화와 블라인드 인덱스로 '암호화한 이메일로 찾기'를 보인다. 키는 시험값이다."""
import hashlib
import hmac
import os
import sqlite3

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ENC_KEY, IDX_KEY = bytes(range(32)), bytes(range(32, 64))  # 용도별로 다른 키


def norm(email: str) -> str:
    return email.strip().lower()


def blind_index(email: str, bits: int = 32) -> int:
    """키드 해시를 잘라 저장한다. 짧을수록 거짓 양성이 늘고 추론은 어려워진다."""
    return int.from_bytes(hmac.new(IDX_KEY, norm(email).encode(), hashlib.sha256).digest(), "big") >> (256 - bits)


def enc(user_id: int, email: str) -> bytes:
    n = os.urandom(12)
    return n + AESGCM(ENC_KEY).encrypt(n, norm(email).encode(), f"users.email:{user_id}".encode())


def dec(user_id: int, blob: bytes) -> str:
    return AESGCM(ENC_KEY).decrypt(blob[:12], blob[12:], f"users.email:{user_id}".encode()).decode()


def find(db, email: str) -> list[int]:
    rows = db.execute("SELECT id, email_ct FROM users WHERE email_idx = ?", (blind_index(email),)).fetchall()
    return [i for i, ct in rows if dec(i, ct) == norm(email)]  # 거짓 양성은 복호해서 거른다


if __name__ == "__main__":
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, email_ct BLOB, email_idx INTEGER)")
    for i, e in enumerate(["kim@example.com", "lee@example.com", "park@example.com"], 1):
        db.execute("INSERT INTO users VALUES (?, ?, ?)", (i, enc(i, e), blind_index(e)))
    raw = db.execute("SELECT email_ct, email_idx FROM users WHERE id=1").fetchone()
    print("DB에 저장된 값: 암호문", len(raw[0]), "바이트, 평문 포함:", b"kim" in raw[0], "| 인덱스는 정수 하나")
    print("'LEE@example.com '로 찾기:", find(db, "LEE@example.com "))
    ct1 = db.execute("SELECT email_ct FROM users WHERE id=1").fetchone()[0]
    db.execute("UPDATE users SET email_ct=? WHERE id=3", (ct1,))  # 다른 행 암호문을 복사
    try:
        dec(3, ct1)
    except InvalidTag:
        print("다른 행으로 옮긴 암호문 복호: InvalidTag (AAD에 행 id를 넣었기 때문)")
    idx8 = {blind_index(f"user{i}@example.com", 8) for i in range(1000)}
    print("인덱스를 8비트로 자르면 1000명 →", len(idx8), "개 값 (거짓 양성이 많아진다)")
