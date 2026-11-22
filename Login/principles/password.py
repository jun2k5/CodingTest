"""01편 원리 구현 — 학습용, 실무 사용 금지. 실무에서는 Django의 PASSWORD_HASHERS(Argon2)를 쓴다.

비밀번호를 어떻게 저장해야 하는지 단계별로 보인다.
"""
import base64
import hashlib
import hmac
import secrets


def sha256_unsalted(password: str) -> str:
    """나쁜 예 1: 같은 비밀번호는 언제나 같은 해시 → 미리 계산한 표로 역산된다."""
    return hashlib.sha256(password.encode()).hexdigest()


def sha256_salted(password: str, salt: str | None = None) -> str:
    """나쁜 예 2: salt로 같은 비밀번호도 해시가 달라지지만, SHA-256은 너무 빨라 무차별 대입에 약하다."""
    salt = salt or secrets.token_hex(16)
    return f"sha256${salt}${hashlib.sha256((salt + password).encode()).hexdigest()}"


def pbkdf2_hash(password: str, iterations: int = 600_000, salt: bytes | None = None) -> str:
    """느린 해시: 같은 계산을 iterations번 반복한다. 형식에 알고리즘·반복 횟수·salt를 함께 남긴다."""
    salt = salt or secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)
    b64 = lambda b: base64.b64encode(b).decode()
    return f"pbkdf2_sha256${iterations}${b64(salt)}${b64(dk)}"


def pbkdf2_verify(password: str, encoded: str) -> bool:
    algorithm, iterations, salt_b64, hash_b64 = encoded.split("$")
    if algorithm != "pbkdf2_sha256":
        return False
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), base64.b64decode(salt_b64), int(iterations))
    # == 비교는 앞에서부터 다른 글자를 만나면 바로 멈춰, 걸린 시간이 정보가 된다.
    return hmac.compare_digest(dk, base64.b64decode(hash_b64))


def needs_upgrade(encoded: str, iterations: int = 600_000) -> bool:
    """저장된 형식에 반복 횟수가 있으므로, 기준이 올라가면 로그인 성공 때 다시 해시할 수 있다."""
    algorithm, it, *_ = encoded.split("$")
    return algorithm != "pbkdf2_sha256" or int(it) < iterations
