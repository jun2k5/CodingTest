"""암호화만으로는 무결성이 생기지 않는다는 것을 보인다. 키는 로컬 시험값이다."""
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

KEY = bytes(range(32))  # 시험값
NONCE = bytes(12)  # 시연용 고정값. 실제로는 메시지마다 새로 만든다


def ctr_encrypt(data: bytes) -> bytes:
    enc = Cipher(algorithms.AES(KEY), modes.CTR(NONCE + bytes(4))).encryptor()
    return enc.update(data) + enc.finalize()


def flip(data: bytes, pos: int, before: bytes, after: bytes) -> bytes:
    """암호문 pos 위치의 평문 before를 after로 바꾼다. 키는 필요 없다."""
    out = bytearray(data)
    for i, (a, b) in enumerate(zip(before, after)):
        out[pos + i] ^= a ^ b
    return bytes(out)


if __name__ == "__main__":
    msg = b"to=alice&amount=00010"
    c = ctr_encrypt(msg)
    forged = flip(c, 16, b"00010", b"99999")
    print("CTR 원문     :", msg.decode())
    print("CTR 변조 복호:", ctr_encrypt(forged).decode(), "(오류 없이 복호됨)")

    gcm = AESGCM(KEY)
    c2 = gcm.encrypt(NONCE, msg, None)
    try:
        gcm.decrypt(NONCE, flip(c2, 16, b"00010", b"99999"), None)
    except InvalidTag:
        print("GCM 변조 복호: InvalidTag (변조를 알아챔)")
