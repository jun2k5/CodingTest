"""19편: 운영 설정 분리(환경 변수, check --deploy). 설정은 프로세스 시작 때 읽히므로 하위 프로세스로 확인한다."""
import os
import re
import subprocess
import sys
from pathlib import Path

from tests.conftest import save

ROOT = Path(__file__).resolve().parent.parent
BASE_ENV = {k: v for k, v in os.environ.items() if not k.startswith(("DJANGO_", "DB_", "S3_"))}


def manage(*args, env: dict) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "manage.py", *args], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8", errors="replace",
                          env={**BASE_ENV, "PYTHONIOENCODING": "utf-8", **env})


def codes(output: str) -> list[str]:
    return sorted(set(re.findall(r"\(security\.(W\d+)\)", output)))


def test_missing_secret_fails_fast():
    p = manage("check", env={"DJANGO_DEBUG": "0"})
    last = [l for l in p.stderr.splitlines() if l.strip()][-1]
    save("19_missing.txt", f"$ DJANGO_DEBUG=0 python manage.py check\n{last}")
    assert p.returncode != 0 and "DJANGO_SECRET_KEY" in last


def test_check_deploy_dev_vs_prod():
    dev = manage("check", "--deploy", env={})
    prod = manage("check", "--deploy", env={
        "DJANGO_DEBUG": "0",
        "DJANGO_SECRET_KEY": "x" * 20 + "-prod-like-test-value-abcdefghijklmnopqrstuvwxyz0123456789",
        "DJANGO_ALLOWED_HOSTS": "api.example.com",
        "DJANGO_HSTS_SECONDS": "31536000",
        "DB_PASSWORD": "x", "S3_ACCESS_KEY": "x", "S3_SECRET_KEY": "x",
    })
    dev_out, prod_out = dev.stdout + dev.stderr, prod.stdout + prod.stderr
    summary = lambda out: re.search(r"System check identified (.+)\.", out).group(1)  # noqa: E731
    text = (f"[개발 기본값] {summary(dev_out)}\n경고: {', '.join(codes(dev_out))}\n\n"
            f"[운영 환경 변수] {summary(prod_out)}\n경고: {', '.join(codes(prod_out)) or '없음'}")
    save("19_check_deploy.txt", text)
    assert len(codes(dev_out)) > len(codes(prod_out))


def test_warning_texts():
    dev = manage("check", "--deploy", env={})
    out = dev.stdout + dev.stderr
    lines = []
    for code in ["W004", "W008", "W009", "W012", "W016", "W018"]:
        m = re.search(rf"\(security\.{code}\) ([^\n]+)", out)
        if m:
            lines.append(f"{code}: {m.group(1)[:90]}")
    save("19_warnings.txt", "\n".join(lines))
    assert any(l.startswith("W018") for l in lines)
