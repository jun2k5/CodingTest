"""attacks·cases·defenses의 NN_*.py를 모두 실행해 outputs/<폴더>_NN_*.txt에 저장한다. 사용: python run_all.py"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent
env = dict(os.environ, PYTHONIOENCODING="utf-8")
(ROOT / "outputs").mkdir(exist_ok=True)
for pkg in ("attacks", "cases", "defenses"):
    for f in sorted((ROOT / pkg).glob("[0-9][0-9]_*.py")):
        r = subprocess.run([sys.executable, "-m", f"{pkg}.{f.stem}"], cwd=ROOT, env=env,
                           capture_output=True, text=True, encoding="utf-8")
        if r.returncode:
            sys.exit(f"{pkg}/{f.name} 실패\n{r.stderr}")
        (ROOT / "outputs" / f"{pkg}_{f.stem}.txt").write_text(r.stdout, encoding="utf-8")
        print(pkg, f.stem, "OK")
