"""AES-GCM의 연관 데이터와 nonce 재사용 위험을 보인다. 키는 시험값이다."""
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM, AESGCMSIV, ChaCha20Poly1305

KEY = bytes(range(32))


def seal(aead, plaintext: bytes, aad: bytes) -> bytes:
    nonce = os.urandom(12)  # 메시지마다 새 nonce
    return nonce + aead.encrypt(nonce, plaintext, aad)


def open_(aead, blob: bytes, aad: bytes) -> bytes:
    return aead.decrypt(blob[:12], blob[12:], aad)


def xor(a: bytes, b: bytes) -> bytes:
    return bytes(x ^ y for x, y in zip(a, b))


if __name__ == "__main__":
    for cls in (AESGCM, ChaCha20Poly1305):
        a = cls(KEY)
        blob = seal(a, b"card=****-1234", b"user:42")
        print(f"{cls.__name__}: 평문 14바이트 → 저장 {len(blob)}바이트 (nonce 12 + 암호문 14 + 태그 16)")
    a = AESGCM(KEY)
    blob = seal(a, b"card=****-1234", b"user:42")
    try:
        open_(a, blob, b"user:43")  # 다른 사용자 행에 붙여 넣은 상황
    except InvalidTag:
        print("연관 데이터가 다르면: InvalidTag")

    n = bytes(12)  # 실수로 고정한 nonce
    p1, p2 = b"salary=5200000", b"salary=9900000"
    c1, c2 = a.encrypt(n, p1, None), a.encrypt(n, p2, None)
    print("nonce 재사용 시 c1⊕c2 == p1⊕p2:", xor(c1, c2)[:14] == xor(p1, p2))
    print("p1을 알면 p2 복원:", xor(xor(c1, c2), p1))
    s = AESGCMSIV(KEY)
    print("GCM-SIV 같은 nonce·같은 평문 → 같은 암호문:", s.encrypt(n, p1, None) == s.encrypt(n, p1, None),
          "| 다른 평문 → 관계 노출 없음:", xor(s.encrypt(n, p1, None), s.encrypt(n, p2, None))[:14] != xor(p1, p2))
