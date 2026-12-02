"""키 ID를 붙여 저장하면 키를 바꿔도 옛 데이터를 읽을 수 있다. MultiFernet.rotate도 함께 보인다."""
import os

from cryptography.fernet import Fernet, MultiFernet
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


class KeyRing:
    def __init__(self):
        self.keys, self.current = {}, None
        self.add()

    def add(self) -> str:
        kid = f"k{len(self.keys) + 1}"
        self.keys[kid], self.current = AESGCM.generate_key(256), kid
        return kid

    def encrypt(self, data: bytes) -> bytes:
        n = os.urandom(12)
        head = self.current.encode() + b":"
        return head + n + AESGCM(self.keys[self.current]).encrypt(n, data, head)

    def decrypt(self, blob: bytes) -> bytes:
        kid, rest = blob.split(b":", 1)
        return AESGCM(self.keys[kid.decode()]).decrypt(rest[:12], rest[12:], kid + b":")

    def reencrypt(self, blob: bytes) -> bytes:
        return blob if blob.startswith(self.current.encode() + b":") else self.encrypt(self.decrypt(blob))


if __name__ == "__main__":
    ring = KeyRing()
    old = [ring.encrypt(f"row-{i}".encode()) for i in range(3)]
    ring.add()
    new = ring.encrypt(b"row-3")
    print("키 ID:", [b.split(b":")[0].decode() for b in old + [new]])
    print("옛 키 데이터 복호:", ring.decrypt(old[0]))
    migrated = [ring.reencrypt(b) for b in old + [new]]
    print("재암호화 뒤 키 ID:", [b.split(b":")[0].decode() for b in migrated])
    del ring.keys["k1"]  # 모든 행을 옮긴 뒤에만 옛 키를 지운다
    print("옛 키 삭제 뒤 복호:", [ring.decrypt(b).decode() for b in migrated])

    k_old, k_new = Fernet(Fernet.generate_key()), Fernet(Fernet.generate_key())
    tok = k_old.encrypt(b"secret")
    mf = MultiFernet([k_new, k_old])
    rotated = mf.rotate(tok)
    print("Fernet 회전: 새 키만으로 복호:", k_new.decrypt(rotated),
          "| 타임스탬프 유지:", k_old.extract_timestamp(tok) == k_new.extract_timestamp(rotated))
