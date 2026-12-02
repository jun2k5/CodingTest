"""로컬 장난감 서버의 패딩 오류 응답만으로 CBC 암호문을 푸는 학습용 예제다. 키는 시험값이다."""
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

KEY = bytes(range(16))


def encrypt(msg: bytes, iv: bytes) -> bytes:
    p = padding.PKCS7(128).padder()
    e = Cipher(algorithms.AES(KEY), modes.CBC(iv)).encryptor()
    return iv + e.update(p.update(msg) + p.finalize()) + e.finalize()


def server(token: bytes) -> str:
    """취약한 서버: 패딩 오류와 그 밖의 오류를 다르게 알려 준다."""
    d = Cipher(algorithms.AES(KEY), modes.CBC(token[:16])).decryptor()
    data = d.update(token[16:]) + d.finalize()
    try:
        u = padding.PKCS7(128).unpadder()
        u.update(data) + u.finalize()
    except ValueError:
        return "padding error"
    return "ok"


def attack_block(prev: bytes, block: bytes, oracle) -> tuple[bytes, int]:
    inter, calls = bytearray(16), 0
    for pos in range(15, -1, -1):
        pad = 16 - pos
        for g in range(256):
            fake = bytearray(16)
            fake[pos] = g
            for j in range(pos + 1, 16):
                fake[j] = inter[j] ^ pad
            calls += 1
            if oracle(bytes(fake) + block) == "ok":
                if pad == 1:  # 우연히 0x02 0x02 같은 패딩이 맞은 경우를 거른다
                    fake[pos - 1] ^= 1
                    calls += 1
                    if oracle(bytes(fake) + block) != "ok":
                        continue
                inter[pos] = g ^ pad
                break
    return bytes(a ^ b for a, b in zip(inter, prev)), calls


def attack(token: bytes, oracle) -> tuple[bytes, int]:
    out, total = b"", 0
    for i in range(16, len(token), 16):
        p, n = attack_block(token[i - 16:i], token[i:i + 16], oracle)
        out, total = out + p, total + n
    return out, total


if __name__ == "__main__":
    token = encrypt(b"user=kim;role=admin;exp=2026", bytes(range(100, 116)))
    plain, calls = attack(token, server)
    print("서버 응답만으로 복원:", plain)
    print("서버 호출 횟수:", calls, "| 키 사용: 없음")
    gcm = AESGCM(bytes(range(32)))
    c = gcm.encrypt(bytes(12), b"user=kim;role=admin;exp=2026", None)
    fixed = lambda t: "ok" if t == c else "invalid token"  # AEAD는 태그 검증 실패 하나로만 답한다
    print("AEAD 서버 응답 종류:", {fixed(bytes(16) + bytes([i]) * 16) for i in range(256)})
