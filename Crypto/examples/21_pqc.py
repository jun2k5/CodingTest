"""ML-KEM-768과 ML-DSA-65를 써 보고, X25519와 섞는 하이브리드 키 합의를 흉내 낸다."""
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import mldsa, mlkem
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

RAW = dict(encoding=serialization.Encoding.Raw, format=serialization.PublicFormat.Raw)


def combine(*secrets_: bytes) -> bytes:
    return HKDF(hashes.SHA256(), 32, salt=None, info=b"hybrid-demo").derive(b"".join(secrets_))


if __name__ == "__main__":
    kem_sk = mlkem.MLKEM768PrivateKey.generate()
    shared_b, ct = kem_sk.public_key().encapsulate()
    shared_a = kem_sk.decapsulate(ct)
    print("ML-KEM-768 공개 키", len(kem_sk.public_key().public_bytes(**RAW)), "바이트, 암호문", len(ct),
          "바이트, 공유 비밀", len(shared_a), "바이트, 일치:", shared_a == shared_b)

    x_a, x_b = X25519PrivateKey.generate(), X25519PrivateKey.generate()
    k_a = combine(x_a.exchange(x_b.public_key()), shared_a)
    k_b = combine(x_b.exchange(x_a.public_key()), shared_b)
    print("하이브리드(X25519 + ML-KEM-768) 세션 키 일치:", k_a == k_b)

    sig_sk = mldsa.MLDSA65PrivateKey.generate()
    sig = sig_sk.sign(b"release v2")
    sig_sk.public_key().verify(sig, b"release v2")
    ed = Ed25519PrivateKey.generate()
    print("서명 크기 비교: ML-DSA-65", len(sig), "바이트 / Ed25519", len(ed.sign(b"release v2")), "바이트")
    print("공개 키 크기 비교: ML-DSA-65", len(sig_sk.public_key().public_bytes(**RAW)), "바이트 / Ed25519",
          len(ed.public_key().public_bytes(**RAW)), "바이트")
