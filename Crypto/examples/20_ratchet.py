"""Double Ratchet의 두 아이디어(KDF 체인, DH 래칫)를 줄인 학습용 모델이다. Signal 명세의 전체 동작이 아니다."""
import hashlib
import hmac

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
from cryptography.hazmat.primitives.kdf.hkdf import HKDF


def chain_step(ck: bytes) -> tuple[bytes, bytes]:
    """체인 키 → (다음 체인 키, 메시지 키). 한 방향으로만 계산된다."""
    return hmac.new(ck, b"\x02", hashlib.sha256).digest(), hmac.new(ck, b"\x01", hashlib.sha256).digest()


def root_step(rk: bytes, dh_out: bytes) -> tuple[bytes, bytes]:
    out = HKDF(hashes.SHA256(), 64, salt=rk, info=b"ratchet-demo").derive(dh_out)
    return out[:32], out[32:]


if __name__ == "__main__":
    ck = bytes(32)  # 시험값
    keys = []
    for _ in range(3):
        ck, mk = chain_step(ck)
        keys.append(mk)
    print("메시지 키 3개 모두 다름:", len(set(keys)) == 3)
    stolen = ck  # 세 번째 메시지 뒤에 체인 키를 빼앗겼다고 가정
    ck_real, mk_next = chain_step(ck)
    print("훔친 체인 키로 다음 메시지 키 계산:", chain_step(stolen)[1] == mk_next)
    forward, c = set(), stolen
    for _ in range(1000):
        c, m = chain_step(c)
        forward.add(m)
    print("훔친 키에서 앞으로 1000개를 계산해도 지난 키가 나오는가:", bool(forward & set(keys)))

    rk = bytes(32)
    a, b = X25519PrivateKey.generate(), X25519PrivateKey.generate()
    rk_a, ck_a = root_step(rk, a.exchange(b.public_key()))
    rk_b, ck_b = root_step(rk, b.exchange(a.public_key()))
    print("DH 래칫 뒤 양쪽 체인 키 일치:", ck_a == ck_b)
    a2 = X25519PrivateKey.generate()  # 새 DH 키를 섞으면
    _, ck_new = root_step(rk_a, a2.exchange(b.public_key()))
    print("새 DH 출력이 섞인 뒤 훔친 체인 키에서 이어진 키와 다름:", ck_new != chain_step(stolen)[0])
