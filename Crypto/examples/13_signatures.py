"""Ed25519 서명 사용법과, ECDSA에서 같은 k를 두 번 쓰면 개인 키가 드러나는 것을 보인다.
ECDSA 부분은 P-256 위에서 직접 계산한 학습용 코드다."""
import hashlib
import secrets

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from examples.ec_toy import G, N, add, mul


def h(msg: bytes) -> int:
    return int.from_bytes(hashlib.sha256(msg).digest(), "big") % N


def sign(d: int, msg: bytes, k: int) -> tuple[int, int]:
    r = mul(k, G)[0] % N
    return r, pow(k, -1, N) * (h(msg) + r * d) % N


def verify(Q, msg: bytes, sig) -> bool:
    r, s = sig
    w = pow(s, -1, N)
    x = add(mul(h(msg) * w % N, G), mul(r * w % N, Q))
    return x is not None and x[0] % N == r


def recover(m1: bytes, s1, m2: bytes, s2) -> int:
    """r이 같다 = k가 같다. 두 식을 빼면 k, 다시 d가 나온다."""
    k = (h(m1) - h(m2)) * pow(s1[1] - s2[1], -1, N) % N
    return (s1[1] * k - h(m1)) * pow(s1[0], -1, N) % N


if __name__ == "__main__":
    sk = Ed25519PrivateKey.generate()
    sig = sk.sign(b"deploy build 42")
    print("Ed25519 서명 크기:", len(sig), "바이트 | 같은 메시지 다시 서명해도 같음:", sig == sk.sign(b"deploy build 42"))
    try:
        sk.public_key().verify(sig, b"deploy build 43")
    except InvalidSignature:
        print("다른 메시지 검증: InvalidSignature")

    d = secrets.randbelow(N - 1) + 1
    Q, k = mul(d, G), secrets.randbelow(N - 1) + 1  # 실수: k를 고정해 재사용
    s1, s2 = sign(d, b"firmware 1.0", k), sign(d, b"firmware 1.1", k)
    print("직접 구현 ECDSA 검증:", verify(Q, b"firmware 1.0", s1), "| 두 서명의 r 같음:", s1[0] == s2[0])
    print("서명 두 개로 개인 키 복원:", recover(b"firmware 1.0", s1, b"firmware 1.1", s2) == d)
