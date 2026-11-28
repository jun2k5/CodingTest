"""전체 테스트를 coverage로 돌리고 보고서를 outputs/10_coverage.txt에 남긴다(10편).

사용: .venv/Scripts/python tools/run_coverage.py
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
env = {**os.environ, "APP_LOG_LEVEL": "WARNING"}
run = subprocess.run([sys.executable, "-m", "coverage", "run", "-m", "pytest", "-q", "-m", "not docker"],
                     cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8")
tail = run.stdout.strip().splitlines()[-1]
report = subprocess.run([sys.executable, "-m", "coverage", "report"], cwd=ROOT, env=env,
                        capture_output=True, text=True, encoding="utf-8").stdout
text = f"pytest: {tail.split(' in ')[0]}\n\n{report}"
(ROOT / "outputs").mkdir(exist_ok=True)
(ROOT / "outputs" / "10_coverage.txt").write_text(text, encoding="utf-8")
print(text)
sys.exit(run.returncode)
