"""17~22편에서 docker 명령을 부르는 도우미."""
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV = {**os.environ, "MSYS_NO_PATHCONV": "1", "DOCKER_CLI_HINTS": "false"}


def sh(*args: str, check: bool = True, timeout: int = 600, env: dict | None = None) -> subprocess.CompletedProcess:
    p = subprocess.run(list(args), cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=timeout, env={**ENV, **(env or {})})
    if check and p.returncode != 0:
        raise AssertionError(f"{' '.join(args)} 실패({p.returncode})\n{p.stdout}\n{p.stderr}")
    return p


def image_mb(tag: str) -> float:
    size = int(sh("docker", "image", "inspect", "--format", "{{.Size}}", tag).stdout.strip())
    return round(size / 1024 / 1024, 1)
