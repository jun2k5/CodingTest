"""시리즈에서 다룬 흔한 실수를 코드에서 찾는 작은 점검기다. 정규식 기반이라 놓치는 것과 오탐이 있다."""
import re
import sys
from pathlib import Path

RULES = [
    (r"\brandom\.(random|randint|choice|getrandbits|randbytes)\(.*(token|secret|key|otp|reset)", "보안 값에 random 사용 → secrets"),
    (r"(token|secret|key|otp)\w*\s*=\s*.*\brandom\.(random|randint|choice|getrandbits|randbytes)\(", "보안 값에 random 사용 → secrets"),
    (r"hashlib\.(md5|sha1|sha256|sha512)\(.*(password|pw)\b", "비밀번호에 빠른 해시 → Argon2id·scrypt·PBKDF2"),
    (r"modes\.ECB\(", "ECB 모드 → AEAD(AES-GCM 등)"),
    (r"\.encrypt\((bytes\(12\)|b['\"]\x00|NONCE\b|nonce=b['\"])", "고정 nonce 의심 → 메시지마다 새 nonce"),
    (r"(tag|mac|signature|digest)\w*\s*==|==\s*\w*(tag|mac|signature|digest)", "== 로 MAC 비교 → hmac.compare_digest"),
    (r"(KEY|SECRET|key|secret)\w*\s*=\s*b?['\"][^'\"]{8,}['\"]", "코드에 키 하드코딩 → 비밀 저장소·KMS"),
    (r"jwt\.decode\((?!.*algorithms=)", "jwt.decode에 algorithms 없음 → 허용 목록 지정"),
    (r"verify\s*=\s*False|CERT_NONE|check_hostname\s*=\s*False", "인증서 검증 끔"),
    (r"padding\.PKCS1v15\(\).*encrypt|encrypt\(.*PKCS1v15", "RSA 암호화에 PKCS#1 v1.5 → OAEP"),
    (r"key_size\s*=\s*(512|768|1024)\b", "RSA 키 2048비트 미만"),
]

SAMPLE = '''
import random, hashlib, jwt, requests
SECRET_KEY = "dev-secret-please-change"
reset_token = str(random.randint(100000, 999999))
pw_hash = hashlib.sha256(password.encode()).hexdigest()
cipher = Cipher(algorithms.AES(k), modes.ECB())
ct = aes.encrypt(bytes(12), data, None)
if request_mac == expected:
    pass
claims = jwt.decode(token, key)
requests.get(url, verify=False)
priv = rsa.generate_private_key(public_exponent=65537, key_size=1024)
ok = hmac.compare_digest(tag, expected)
claims = jwt.decode(token, key, algorithms=["HS256"])
'''


def scan(text: str) -> list[tuple[int, str]]:
    found = []
    for no, line in enumerate(text.splitlines(), 1):
        for pat, msg in RULES:
            if re.search(pat, line):
                found.append((no, msg))
                break
    return found


if __name__ == "__main__":
    text = Path(sys.argv[1]).read_text(encoding="utf-8") if len(sys.argv) > 1 else SAMPLE
    hits = scan(text)
    for no, msg in hits:
        print(f"{no:3d}행: {msg}")
    print("발견", len(hits), "건 / 검사한 줄", len(text.splitlines()))
