"""AES-128 한 블록 암호화를 직접 구현해 라이브러리 결과와 비교한다. 학습용이며 부채널 방어가 없다."""
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes


def xtime(a: int) -> int:
    return ((a << 1) ^ 0x1B) & 0xFF if a & 0x80 else a << 1


def mul(a: int, b: int) -> int:
    r = 0
    while b:
        if b & 1:
            r ^= a
        a, b = xtime(a), b >> 1
    return r


def make_sbox() -> list[int]:
    inv = [0] * 256
    for x in range(1, 256):  # GF(2^8)의 곱셈 역원
        inv[x] = next(y for y in range(1, 256) if mul(x, y) == 1)
    rot = lambda b, n: ((b << n) | (b >> (8 - n))) & 0xFF
    return [b ^ rot(b, 1) ^ rot(b, 2) ^ rot(b, 3) ^ rot(b, 4) ^ 0x63 for b in inv]


SBOX = make_sbox()


def expand(key: bytes) -> list[list[int]]:
    w, rcon = [list(key[i:i + 4]) for i in range(0, 16, 4)], 1
    for i in range(4, 44):
        t = w[i - 1][:]
        if i % 4 == 0:
            t = [SBOX[b] for b in t[1:] + t[:1]]
            t[0] ^= rcon
            rcon = xtime(rcon)
        w.append([a ^ b for a, b in zip(w[i - 4], t)])
    return [sum(w[r * 4:r * 4 + 4], []) for r in range(11)]


def encrypt_block(block: bytes, key: bytes) -> bytes:
    rk, s = expand(key), list(block)
    s = [a ^ b for a, b in zip(s, rk[0])]                      # AddRoundKey
    for r in range(1, 11):
        s = [SBOX[b] for b in s]                                # SubBytes
        s = [s[(i + 4 * (i % 4)) % 16] for i in range(16)]      # ShiftRows (열 우선 배치)
        if r < 10:                                              # MixColumns (마지막 라운드 제외)
            s = sum(([mul(c[0], 2) ^ mul(c[1], 3) ^ c[2] ^ c[3], c[0] ^ mul(c[1], 2) ^ mul(c[2], 3) ^ c[3],
                      c[0] ^ c[1] ^ mul(c[2], 2) ^ mul(c[3], 3), mul(c[0], 3) ^ c[1] ^ c[2] ^ mul(c[3], 2)]
                     for c in (s[i:i + 4] for i in range(0, 16, 4))), [])
        s = [a ^ b for a, b in zip(s, rk[r])]                   # AddRoundKey
    return bytes(s)


if __name__ == "__main__":
    key = bytes(range(16))
    pt = bytes.fromhex("00112233445566778899aabbccddeeff")    # FIPS 197 부록 C.1 시험 벡터
    mine = encrypt_block(pt, key)
    enc = Cipher(algorithms.AES(key), modes.ECB()).encryptor()  # 한 블록 비교용으로만 ECB를 쓴다
    lib = enc.update(pt) + enc.finalize()
    print("S-box[0x00], [0x53]:", hex(SBOX[0]), hex(SBOX[0x53]))
    print("직접 구현 :", mine.hex())
    print("라이브러리:", lib.hex())
    print("일치:", mine == lib)
    print("평문 1비트 변경 후 바뀐 비트 수:", bin(int.from_bytes(mine, "big") ^ int.from_bytes(encrypt_block(bytes([1]) + pt[1:], key), "big")).count("1"), "/ 128")
