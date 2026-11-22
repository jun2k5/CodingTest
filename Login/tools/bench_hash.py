"""01편: 해시 한 번에 걸리는 시간(실행마다 값이 다르다). 공격자가 1초에 몇 번 시도할 수 있는지와 같은 이야기다."""
import hashlib
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django  # noqa: E402

django.setup()
from django.contrib.auth.hashers import Argon2PasswordHasher, PBKDF2PasswordHasher  # noqa: E402


def per_call(fn, n):
    t = time.perf_counter()
    for _ in range(n):
        fn()
    return (time.perf_counter() - t) / n


salt = os.urandom(16)
rows = [
    ("SHA-256 1회", per_call(lambda: hashlib.sha256(b"salt" + b"password").digest(), 200_000)),
    (f"PBKDF2 {PBKDF2PasswordHasher.iterations:,}회 (Django 5.2 기본)",
     per_call(lambda: PBKDF2PasswordHasher().encode("password", "saltsaltsalt"), 3)),
    ("Argon2 (Django 기본 파라미터)", per_call(lambda: Argon2PasswordHasher().encode("password", "saltsaltsalt"), 3)),
]
a = Argon2PasswordHasher
print(f"Argon2 파라미터: time_cost={a.time_cost}, memory_cost={a.memory_cost}KiB, parallelism={a.parallelism}")
for name, sec in rows:
    print(f"{name:<34} {sec * 1000:10.4f}ms  → 1초에 약 {1 / sec:,.0f}번")
