"""ECB가 패턴을 남기는 것과 CBC 비트 뒤집기를 보인다. 키·IV는 시험값이다."""
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

KEY, IV = bytes(range(16)), bytes(range(16, 32))
IMAGE = ["..........", "...####...", ".########.", "...####...", ".........."]  # 한 글자 = 16바이트 블록


def run(mode, data: bytes, decrypt: bool = False) -> bytes:
    c = Cipher(algorithms.AES(KEY), mode)
    op = c.decryptor() if decrypt else c.encryptor()
    return op.update(data) + op.finalize()


def blocks(data: bytes) -> list[bytes]:
    return [data[i:i + 16] for i in range(0, len(data), 16)]


def picture(data: bytes, width: int) -> list[str]:
    """가장 흔한 암호문 블록은 '.', 나머지는 '#'로 그린다."""
    bs = blocks(data)
    common = max(set(bs), key=bs.count)
    s = "".join("." if b == common else "#" for b in bs)
    return [s[i:i + width] for i in range(0, len(s), width)]


if __name__ == "__main__":
    data = "".join(ch * 16 for row in IMAGE for ch in row).encode()
    for name, mode in [("ECB", modes.ECB()), ("CBC", modes.CBC(IV)), ("CTR", modes.CTR(IV))]:
        c = run(mode, data)
        print(f"{name}: 서로 다른 암호문 블록 {len(set(blocks(c)))}/{len(blocks(c))}")
        if name == "ECB":
            print("\n".join("  " + r for r in picture(c, len(IMAGE[0]))))

    p = padding.PKCS7(128).padder()
    msg = p.update(b"role=user;id=0001;name=kim") + p.finalize()
    c = bytearray(run(modes.CBC(IV), msg))
    target = msg.index(b"0001") + 3          # 두 번째 블록 첫 바이트('1')
    c[target - 16] ^= ord("1") ^ ord("9")   # 앞 블록 암호문을 바꾸면 다음 블록 평문이 바뀐다
    out = run(modes.CBC(IV), bytes(c), decrypt=True)
    print("CBC 변조 뒤 복호:", out[:16], "| 2번째 블록:", out[16:32])
