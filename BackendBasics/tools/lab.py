"""labs/NN_name.sh 를 실습 컨테이너(bblab)에서 실행하고 outputs/NN_name.txt 로 저장한다.

python tools/lab.py labs/02_tcp.sh
컨테이너: docker run -d --name bblab --privileged --cgroupns=host \
  -v /sys/fs/cgroup:/sys/fs/cgroup:rw --tmpfs /run --tmpfs /run/lock bb-systemd:1
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(script: str) -> str:
    path = ROOT / script
    subprocess.run(["docker", "exec", "bblab", "mkdir", "-p", "/lab"], check=True)
    for f in (ROOT / "labs").glob("*"):
        if f.is_file():
            subprocess.run(["docker", "cp", str(f), f"bblab:/lab/{f.name}"], check=True, capture_output=True)
    r = subprocess.run(["docker", "exec", "-w", "/lab", "bblab", "bash", f"/lab/{path.name}"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = r.stdout + (r.stderr if r.stderr.strip() else "")
    (ROOT / "outputs" / (path.stem + ".txt")).write_text(out, encoding="utf-8")
    return out


if __name__ == "__main__":
    for s in sys.argv[1:]:
        print(run(s))
