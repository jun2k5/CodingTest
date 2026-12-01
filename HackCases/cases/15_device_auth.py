"""모든 장비가 같은 비밀을 쓰는 방식과 장비별 비밀 + 폐기 목록을 비교한다."""
import hashlib
import hmac


def proof(secret: bytes, nonce: bytes) -> bytes:
    return hmac.new(secret, nonce, hashlib.sha256).digest()


def shared_login(shared: bytes, nonce: bytes, answer: bytes) -> bool:
    return hmac.compare_digest(proof(shared, nonce), answer)


def per_device_login(secrets: dict[str, bytes], revoked: set[str], device: str, nonce: bytes, answer: bytes) -> bool:
    if device in revoked or device not in secrets:
        return False
    return hmac.compare_digest(proof(secrets[device], nonce), answer)


if __name__ == "__main__":
    nonce = b"n1"
    print("공용 비밀 복사본:", shared_login(b"same", nonce, proof(b"same", nonce)))
    s = {"cell-1": b"k1", "cell-2": b"k2"}
    print("장비별, 1번 폐기 후 복사본:", per_device_login(s, {"cell-1"}, "cell-1", nonce, proof(b"k1", nonce)))
    print("장비별, 2번은 계속 사용:", per_device_login(s, {"cell-1"}, "cell-2", nonce, proof(b"k2", nonce)))
