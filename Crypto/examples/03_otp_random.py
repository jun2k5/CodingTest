"""일회용 패드의 재사용 문제와 random/secrets의 차이를 보인다."""
import random
import secrets


def xor(a: bytes, b: bytes) -> bytes:
    return bytes(x ^ y for x, y in zip(a, b))


if __name__ == "__main__":
    p1, p2 = b"attack at dawn!!", b"meet me at noon!"
    pad = secrets.token_bytes(len(p1))
    c1, c2 = xor(p1, pad), xor(p2, pad)  # 같은 패드를 두 번 썼다
    leak = xor(c1, c2)
    print("c1 xor c2 == p1 xor p2:", leak == xor(p1, p2))
    # p1의 앞부분을 짐작하면(crib) p2의 같은 위치가 드러난다
    print("crib 'attack' → p2 앞부분:", xor(leak, b"attack").decode())

    random.seed(1234)
    tokens = [random.getrandbits(32) for _ in range(3)]
    random.seed(1234)
    print("같은 seed로 random 토큰 재현:", tokens == [random.getrandbits(32) for _ in range(3)])
    print("secrets.token_urlsafe(32) 길이:", len(secrets.token_urlsafe(32)), "글자")
