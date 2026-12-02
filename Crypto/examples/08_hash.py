"""해시의 눈사태 효과와 SHA-256 길이 확장 공격을 보인다. 길이 확장은 학습용 직접 구현으로 보인다."""
import hashlib
import hmac
import struct

K = [int(x, 16) for x in (
    "428a2f98 71374491 b5c0fbcf e9b5dba5 3956c25b 59f111f1 923f82a4 ab1c5ed5 d807aa98 12835b01 243185be "
    "550c7dc3 72be5d74 80deb1fe 9bdc06a7 c19bf174 e49b69c1 efbe4786 0fc19dc6 240ca1cc 2de92c6f 4a7484aa "
    "5cb0a9dc 76f988da 983e5152 a831c66d b00327c8 bf597fc7 c6e00bf3 d5a79147 06ca6351 14292967 27b70a85 "
    "2e1b2138 4d2c6dfc 53380d13 650a7354 766a0abb 81c2c92e 92722c85 a2bfe8a1 a81a664b c24b8b70 c76c51a3 "
    "d192e819 d6990624 f40e3585 106aa070 19a4c116 1e376c08 2748774c 34b0bcb5 391c0cb3 4ed8aa4a 5b9cca4f "
    "682e6ff3 748f82ee 78a5636f 84c87814 8cc70208 90befffa a4506ceb bef9a3f7 c67178f2").split()]
H0 = [0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A, 0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19]


def pad(length: int) -> bytes:
    return b"\x80" + b"\x00" * ((55 - length) % 64) + struct.pack(">Q", length * 8)


def compress(h: list[int], block: bytes) -> list[int]:
    r = lambda x, n: (x >> n) | (x << (32 - n)) & 0xFFFFFFFF
    w = list(struct.unpack(">16I", block))
    for i in range(16, 64):
        s0 = r(w[i - 15], 7) ^ r(w[i - 15], 18) ^ (w[i - 15] >> 3)
        s1 = r(w[i - 2], 17) ^ r(w[i - 2], 19) ^ (w[i - 2] >> 10)
        w.append((w[i - 16] + s0 + w[i - 7] + s1) & 0xFFFFFFFF)
    a, b, c, d, e, f, g, hh = h
    for i in range(64):
        t1 = (hh + (r(e, 6) ^ r(e, 11) ^ r(e, 25)) + ((e & f) ^ (~e & g)) + K[i] + w[i]) & 0xFFFFFFFF
        t2 = ((r(a, 2) ^ r(a, 13) ^ r(a, 22)) + ((a & b) ^ (a & c) ^ (b & c))) & 0xFFFFFFFF
        a, b, c, d, e, f, g, hh = (t1 + t2) & 0xFFFFFFFF, a, b, c, (d + t1) & 0xFFFFFFFF, e, f, g
    return [(x + y) & 0xFFFFFFFF for x, y in zip(h, [a, b, c, d, e, f, g, hh])]


def sha256(data: bytes, h: list[int] | None = None, prefix_len: int = 0) -> bytes:
    """h를 주면 그 상태에서 이어서 계산한다(길이 확장)."""
    h = list(h or H0)
    m = data + pad(prefix_len + len(data))
    for i in range(0, len(m), 64):
        h = compress(h, m[i:i + 64])
    return struct.pack(">8I", *h)


def bits_changed(a: bytes, b: bytes) -> int:
    return bin(int.from_bytes(a, "big") ^ int.from_bytes(b, "big")).count("1")


if __name__ == "__main__":
    print("직접 구현 SHA-256 == hashlib:", sha256(b"abc") == hashlib.sha256(b"abc").digest())
    for name in ("sha256", "sha3_256"):
        a, b = hashlib.new(name, b"amount=100").digest(), hashlib.new(name, b"amount=101").digest()
        print(f"{name}: 한 글자 바뀌면 256비트 중 {bits_changed(a, b)}비트 변화")

    secret = b"server-secret-16"  # 시험값. 공격자는 길이(16)만 안다고 가정
    msg = b"user=kim&role=user"
    tag = hashlib.sha256(secret + msg).digest()  # 잘못된 MAC: H(secret || msg)
    glue = pad(len(secret) + len(msg))
    extra = b"&role=admin"
    forged = sha256(extra, list(struct.unpack(">8I", tag)), len(secret) + len(msg) + len(glue))
    print("비밀 없이 만든 위조 태그 통과:", forged == hashlib.sha256(secret + msg + glue + extra).digest())
    good = hmac.new(secret, msg, "sha256").digest()
    tried = sha256(extra, list(struct.unpack(">8I", good)), len(secret) + len(msg) + len(glue))
    print("HMAC 태그로 같은 시도 통과:", tried == hmac.new(secret, msg + glue + extra, "sha256").digest())
