"""덧셈 동형 암호(Paillier)와 슈노어 영지식 증명을 아주 작게 구현한 학습용 예제다. 실제 서비스용이 아니다."""
import hashlib
import secrets

from examples.ec_toy import G, N, add, mul


def is_prime(n: int, rounds: int = 40) -> bool:
    if n < 2 or n % 2 == 0:
        return n == 2
    d, r = n - 1, 0
    while d % 2 == 0:
        d, r = d // 2, r + 1
    for _ in range(rounds):
        x = pow(secrets.randbelow(n - 3) + 2, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(r - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


def prime(bits: int) -> int:
    while True:
        c = secrets.randbits(bits) | (1 << (bits - 1)) | 1
        if is_prime(c):
            return c


def paillier_keys(bits: int = 512):
    p, q = prime(bits), prime(bits)
    n, lam = p * q, (p - 1) * (q - 1)
    return n, (lam, pow(lam, -1, n))


def p_enc(n: int, m: int) -> int:
    r = secrets.randbelow(n - 1) + 1
    return (1 + m * n) * pow(r, n, n * n) % (n * n)  # g = n + 1


def p_dec(n: int, sk, c: int) -> int:
    lam, mu = sk
    return (pow(c, lam, n * n) - 1) // n * mu % n


def schnorr_prove(x: int, msg: bytes):
    """비대화형(Fiat-Shamir) 증명: x를 안다는 것만 보여 준다."""
    k = secrets.randbelow(N - 1) + 1
    R = mul(k, G)
    e = int.from_bytes(hashlib.sha256(repr((R, msg)).encode()).digest(), "big") % N
    return R, (k + e * x) % N


def schnorr_verify(X, msg: bytes, proof) -> bool:
    R, s = proof
    e = int.from_bytes(hashlib.sha256(repr((R, msg)).encode()).digest(), "big") % N
    return mul(s, G) == add(R, mul(e, X))


if __name__ == "__main__":
    n, sk = paillier_keys()
    salaries = [5_200_000, 4_800_000, 6_100_000]
    cts = [p_enc(n, s) for s in salaries]
    total_ct = 1
    for c in cts:
        total_ct = total_ct * c % (n * n)  # 암호문끼리 곱하면 평문이 더해진다
    print("암호문만 곱한 결과 복호:", p_dec(n, sk, total_ct), "| 평문 합:", sum(salaries))
    print("같은 값 두 번 암호화 → 다른 암호문:", p_enc(n, 7) != p_enc(n, 7))

    x = secrets.randbelow(N - 1) + 1
    X = mul(x, G)
    proof = schnorr_prove(x, b"login-challenge-001")
    print("슈노어 증명 검증:", schnorr_verify(X, b"login-challenge-001", proof))
    print("다른 챌린지에 재사용:", schnorr_verify(X, b"login-challenge-002", proof))
    print("증명에 비밀 x가 그대로 있나:", x in (proof[1], proof[0][0], proof[0][1]))
