"""작은 수로 디피-헬만 원리를 보고, X25519+HKDF와 중간자 공격 위험을 보인다."""
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

RAW = dict(encoding=serialization.Encoding.Raw, format=serialization.PublicFormat.Raw)


def session_key(shared: bytes) -> bytes:
    return HKDF(hashes.SHA256(), 32, salt=None, info=b"demo session v1").derive(shared)


if __name__ == "__main__":
    p, g, a, b = 23, 5, 6, 15  # 학습용 작은 수
    A, B = pow(g, a, p), pow(g, b, p)
    print(f"작은 DH: 공개 A={A}, B={B}, 양쪽 비밀 {pow(B, a, p)} == {pow(A, b, p)}")

    alice, bob = X25519PrivateKey.generate(), X25519PrivateKey.generate()
    ka = session_key(alice.exchange(bob.public_key()))
    kb = session_key(bob.exchange(alice.public_key()))
    print("X25519 공개 키 크기:", len(alice.public_key().public_bytes(**RAW)), "바이트 | 세션 키 일치:", ka == kb)

    mallory = X25519PrivateKey.generate()  # 공개 키를 중간에서 바꿔치기
    a_side = session_key(alice.exchange(mallory.public_key()))
    b_side = session_key(bob.exchange(mallory.public_key()))
    print("인증 없는 교환에서 앨리스·밥 키 일치:", a_side == b_side,
          "| 공격자가 양쪽 키를 모두 앎:", a_side == session_key(mallory.exchange(alice.public_key()))
          and b_side == session_key(mallory.exchange(bob.public_key())))
