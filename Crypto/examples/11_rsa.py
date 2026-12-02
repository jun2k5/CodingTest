"""패딩 없는 교과서 RSA의 문제와 OAEP·PSS 사용법을 보인다. 키는 실행 때 만든다."""
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa


def textbook(pub, m: int) -> int:
    n = pub.public_numbers()
    return pow(m, n.e, n.n)


def icbrt(x: int) -> int:
    lo, hi = 0, 1 << (x.bit_length() // 3 + 2)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        lo, hi = (mid, hi) if mid ** 3 <= x else (lo, mid - 1)
    return lo


if __name__ == "__main__":
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pub, d = key.public_key(), key.private_numbers().d
    n = pub.public_numbers().n
    print("교과서 RSA, 같은 평문 두 번 → 같은 암호문:", textbook(pub, 1000) == textbook(pub, 1000))
    c = textbook(pub, 1000) * textbook(pub, 3) % n  # 키 없이 암호문 두 개를 곱한다
    print("암호문 곱 복호 결과:", pow(c, d, n), "(1000 × 3)")

    k3 = rsa.generate_private_key(public_exponent=3, key_size=2048)
    m = int.from_bytes(b"PIN=4821", "big")
    print("e=3, 짧은 평문: 세제곱근만으로 복원:", icbrt(textbook(k3.public_key(), m)).to_bytes(8, "big"))

    oaep = padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None)
    c1, c2 = pub.encrypt(b"PIN=4821", oaep), pub.encrypt(b"PIN=4821", oaep)
    print("OAEP 같은 평문 → 다른 암호문:", c1 != c2, "| 복호:", key.decrypt(c1, oaep))
    pss = padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.MAX_LENGTH)
    sig = key.sign(b"release v1.2.0", pss, hashes.SHA256())
    pub.verify(sig, b"release v1.2.0", pss, hashes.SHA256())
    try:
        pub.verify(sig, b"release v1.2.1", pss, hashes.SHA256())
    except InvalidSignature:
        print("PSS 서명: 원문 검증 통과, 바뀐 메시지는 InvalidSignature")
    print("RSA-2048 OAEP-SHA256 최대 평문:", 2048 // 8 - 2 * 32 - 2, "바이트")
