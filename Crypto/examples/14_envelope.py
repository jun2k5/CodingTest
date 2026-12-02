"""봉투 암호화: 데이터는 DEK로, DEK는 KEK로 암호화한다. KMS는 로컬 클래스로 흉내 낸다."""
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


class LocalKMS:
    """KEK를 밖으로 내보내지 않고 감싸기·풀기만 해 주는 가짜 KMS."""

    def __init__(self):
        self._keys = {"kek-1": AESGCM.generate_key(256)}
        self.current = "kek-1"

    def wrap(self, dek: bytes) -> tuple[str, bytes]:
        n = os.urandom(12)
        return self.current, n + AESGCM(self._keys[self.current]).encrypt(n, dek, self.current.encode())

    def unwrap(self, kid: str, blob: bytes) -> bytes:
        return AESGCM(self._keys[kid]).decrypt(blob[:12], blob[12:], kid.encode())

    def rotate(self) -> None:
        self.current = f"kek-{len(self._keys) + 1}"
        self._keys[self.current] = AESGCM.generate_key(256)


def encrypt_record(kms: LocalKMS, data: bytes) -> dict:
    dek = AESGCM.generate_key(256)  # 레코드마다 새 DEK
    n = os.urandom(12)
    kid, wrapped = kms.wrap(dek)
    return {"kid": kid, "wrapped_dek": wrapped, "nonce": n, "ct": AESGCM(dek).encrypt(n, data, None)}


def decrypt_record(kms: LocalKMS, r: dict) -> bytes:
    return AESGCM(kms.unwrap(r["kid"], r["wrapped_dek"])).decrypt(r["nonce"], r["ct"], None)


def rewrap(kms: LocalKMS, r: dict) -> dict:
    """KEK 교체: 큰 데이터는 그대로 두고 DEK만 새 KEK로 다시 감싼다."""
    kid, wrapped = kms.wrap(kms.unwrap(r["kid"], r["wrapped_dek"]))
    return r | {"kid": kid, "wrapped_dek": wrapped}


if __name__ == "__main__":
    kms = LocalKMS()
    rec = encrypt_record(kms, b"x" * 1_000_000)
    print("레코드:", rec["kid"], "| 감싼 DEK", len(rec["wrapped_dek"]), "바이트 | 데이터", len(rec["ct"]), "바이트")
    kms.rotate()
    new = rewrap(kms, rec)
    print("KEK 교체 뒤:", new["kid"], "| 데이터 암호문 그대로:", new["ct"] == rec["ct"],
          "| 복호 성공:", decrypt_record(kms, new) == b"x" * 1_000_000)
