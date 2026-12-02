"""HMAC 구성을 직접 계산하고, == 비교가 몇 바이트에서 멈추는지 세어 타이밍 누출을 보인다."""
import hashlib
import hmac

KEY = b"local-test-key"  # 시험값


def my_hmac(key: bytes, msg: bytes) -> bytes:
    key = key.ljust(64, b"\x00")  # SHA-256 블록 길이 64바이트
    inner = hashlib.sha256(bytes(k ^ 0x36 for k in key) + msg).digest()
    return hashlib.sha256(bytes(k ^ 0x5C for k in key) + inner).digest()


def naive_equal(a: bytes, b: bytes, counter: list[int]) -> bool:
    """앞에서부터 비교하다 다르면 바로 멈춘다(== 와 같은 성질)."""
    for x, y in zip(a, b):
        counter[0] += 1
        if x != y:
            return False
    return len(a) == len(b)


def guess_first_bytes(real: bytes, n: int) -> bytes:
    """비교 횟수(=걸린 시간)만 보고 앞 n바이트를 맞힌다."""
    known = b""
    for _ in range(n):
        best = max(range(256), key=lambda g: (lambda c: (naive_equal(known + bytes([g]) + bytes(31 - len(known)), real, c), c[0])[1])([0]))
        known += bytes([best])
    return known


if __name__ == "__main__":
    msg = b"order=17&amount=30000"
    tag = hmac.new(KEY, msg, hashlib.sha256).digest()
    print("직접 구현 == hmac 모듈:", my_hmac(KEY, msg) == tag)
    print("비교 횟수로 맞힌 앞 4바이트:", guess_first_bytes(tag, 4).hex(), "| 실제:", tag[:4].hex())
    print("compare_digest 결과:", hmac.compare_digest(tag, my_hmac(KEY, msg)))
