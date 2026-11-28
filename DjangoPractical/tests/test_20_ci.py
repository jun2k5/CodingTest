"""20편: GitHub Actions CI. 워크플로 파일을 읽어 run 단계를 꺼내고, 같은 명령을 로컬에서 실행해 본다."""
import os
import subprocess
import sys
from pathlib import Path

import yaml

from tests.conftest import save

ROOT = Path(__file__).resolve().parent.parent
VENV_BIN = Path(sys.executable).parent


def workflow():
    return yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    env = {**os.environ, "PATH": f"{VENV_BIN}{os.pathsep}{os.environ['PATH']}", "APP_LOG_LEVEL": "WARNING"}
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          env=env, timeout=600)


def test_workflow_structure():
    wf = workflow()
    job = wf["jobs"]["test"]
    steps = [s.get("name") or s.get("uses") or s["run"] for s in job["steps"]]
    text = ("트리거: " + ", ".join(wf[True].keys())
            + "\n단계:\n" + "\n".join(f"  {i}. {s}" for i, s in enumerate(steps, 1)))
    save("20_workflow.txt", text)
    assert "Lint" in steps and "Start db and s3" in steps and "services" not in job


def test_same_commands_pass_locally():
    results = []
    for name, cmd in [
        ("ruff check .", [str(VENV_BIN / "ruff"), "check", "."]),
        ("makemigrations --check --dry-run", [sys.executable, "manage.py", "makemigrations", "--check", "--dry-run"]),
        ("spectacular --validate --fail-on-warn", [sys.executable, "manage.py", "spectacular", "--validate",
                                                   "--fail-on-warn", "--file", os.devnull]),
    ]:
        p = run(cmd)
        first = (p.stdout.strip() or p.stderr.strip() or "(출력 없음)").splitlines()[0]
        results.append(f"{name:<40} exit={p.returncode}  {first}")
    save("20_local.txt", "\n".join(results))
    assert all("exit=0" in r for r in results)


def test_missing_migration_is_caught(tmp_path):
    """모델을 바꾸고 마이그레이션을 빠뜨리면 CI의 makemigrations --check가 실패한다."""
    models = ROOT / "board" / "models.py"
    original = models.read_text(encoding="utf-8")
    models.write_text(original.replace("    view_count = models.PositiveIntegerField(default=0)\n",
                                       "    view_count = models.PositiveIntegerField(default=0)\n"
                                       "    pinned = models.BooleanField(default=False)\n"), encoding="utf-8")
    try:
        p = run([sys.executable, "manage.py", "makemigrations", "--check", "--dry-run"])
    finally:
        models.write_text(original, encoding="utf-8")
    out = (p.stdout + p.stderr).strip().splitlines()
    save("20_missing_migration.txt", f"exit={p.returncode}\n" + "\n".join(out[:3]))
    assert p.returncode == 1
