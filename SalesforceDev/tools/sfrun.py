"""스크래치 org에서 익명 Apex와 Apex 테스트를 실행하고 글에 실을 결과를 outputs/에 남긴다.

사용:
  python tools/sfrun.py apex scripts/apex/01_transaction.apex      → outputs/01_transaction.txt
  python tools/sfrun.py test 05 AccountTriggerTest,QueryServiceTest → outputs/05_tests.txt

익명 Apex는 USER_DEBUG 메시지만 모은다. ID처럼 실행마다 바뀌는 값은 스크립트에서 출력하지 않는다.
"""
import html
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
ORG = "sfdev"
SF = "sf.cmd" if sys.platform == "win32" else "sf"


def sf(*args: str) -> dict:
    p = subprocess.run([SF, *args, "--target-org", ORG, "--json"], cwd=ROOT, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    try:
        return json.loads(p.stdout)
    except json.JSONDecodeError:
        raise SystemExit(f"sf 출력 해석 실패:\n{p.stdout}\n{p.stderr}")


def run_apex(path: str) -> str:
    d = sf("apex", "run", "--file", path)
    res = d.get("result") or d.get("data") or {}  # 실행이 실패하면 결과가 data에 들어 있다
    lines = []
    for line in (res.get("logs") or "").splitlines():
        m = re.search(r"\|USER_DEBUG\|\[\d+\]\|DEBUG\|(.*)$", line)
        if m:
            lines.append(html.unescape(m.group(1)))
        elif "|FATAL_ERROR|" in line:
            lines.append("FATAL_ERROR " + line.split("|FATAL_ERROR|", 1)[1])
    if not res.get("compiled"):
        lines.append(f"컴파일 오류: {res.get('compileProblem')} (줄 {res.get('line')})")
    elif not res.get("success"):
        lines.append(f"실행 실패: {res.get('exceptionMessage')}".split("; first error:")[0] if False else f"실행 실패: {res.get('exceptionMessage')}")
    return "\n".join(lines)


def run_tests(classes: str) -> str:
    res = sf("apex", "run", "test", "--class-names", classes, "--result-format", "json",
             "--wait", "20", "--code-coverage")["result"]
    rows = []
    for t in sorted(res["tests"], key=lambda t: t["FullName"]):
        line = f"{t['FullName']}  {t['Outcome']}"
        if t["Outcome"] != "Pass":
            line += f"  {t.get('Message', '')}"
        rows.append(line)
    s = res["summary"]
    rows.append(f"결과: {s['outcome']}, 테스트 {s['testsRan']}개, 통과 {s['passing']}, 실패 {s['failing']}")
    cov = {c["name"]: c["coveredPercent"] for c in res.get("coverage", {}).get("coverage", [])}
    for name in sorted(cov):
        rows.append(f"커버리지 {name}: {cov[name]}%")
    return "\n".join(rows)


def main():
    kind = sys.argv[1]
    OUT.mkdir(exist_ok=True)
    if kind == "apex":
        path = sys.argv[2]
        text = run_apex(path)
        name = Path(path).stem + ".txt"
    elif kind == "test":
        nn, classes = sys.argv[2], sys.argv[3]
        text = run_tests(classes)
        name = f"{nn}_tests.txt"
    else:
        raise SystemExit(__doc__)
    (OUT / name).write_text(text.rstrip() + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
