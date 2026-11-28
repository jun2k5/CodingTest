"""21·22편: 배포 스크립트, 헬스 체크, 로그, 롤백. 실제 EC2 대신 로컬 compose로 같은 스크립트를 실행한다."""
import json
import os
import shutil
from pathlib import Path

import pytest
import yaml

from tests.conftest import save
from tests.dockerutil import ROOT, sh

pytestmark = pytest.mark.docker
GIT_BASH = os.environ.get("GIT_BASH", r"C:\Program Files\Git\bin\bash.exe")


def deploy(version: str, **env) -> tuple[int, str]:
    p = sh(GIT_BASH, "scripts/deploy.sh", version, check=False, timeout=900,
           env={"HEALTH_TIMEOUT": "40", **env})
    return p.returncode, p.stdout


@pytest.fixture(scope="module", autouse=True)
def clean_state():
    shutil.rmtree(ROOT / ".deploy", ignore_errors=True)
    yield
    sh("docker", "compose", "--profile", "app", "stop", "app", "nginx", check=False)


def test_21_workflow_and_script_syntax():
    wf = yaml.safe_load((ROOT / ".github/workflows/deploy.yml").read_text(encoding="utf-8"))
    jobs = list(wf["jobs"])
    assert wf["jobs"]["deploy"]["needs"] == "build" and wf["concurrency"]["cancel-in-progress"] is False
    syntax = sh(GIT_BASH, "-n", "scripts/deploy.sh", check=False)
    save("21_deploy_yml.txt", f"jobs: {jobs}\ndeploy.needs: {wf['jobs']['deploy']['needs']}\n"
                              f"environment: {wf['jobs']['deploy']['environment']}\n"
                              f"concurrency: {wf['concurrency']}\nbash -n deploy.sh: exit={syntax.returncode}")
    assert syntax.returncode == 0


def test_22_deploy_then_failed_deploy_rolls_back():
    code1, out1 = deploy("v1")
    assert code1 == 0, out1
    save("21_first_deploy.txt", f"$ scripts/deploy.sh v1\n{out1.strip()}\nexit={code1}")
    code2, out2 = deploy("v2", APP_FORCE_UNHEALTHY="1")
    current = (ROOT / ".deploy" / "current").read_text().strip()
    version = sh("docker", "exec", "dprac-app", "python", "-c",
                 "import os; print(os.environ['APP_VERSION'])").stdout.strip()
    text = (f"$ scripts/deploy.sh v1\n{out1.strip()}\nexit={code1}\n\n"
            f"$ APP_FORCE_UNHEALTHY=1 scripts/deploy.sh v2\n{out2.strip()}\nexit={code2}\n\n"
            f"기록된 현재 버전: {current}\n실행 중인 컨테이너의 APP_VERSION: {version}")
    save("22_rollback.txt", text)
    assert code2 == 1 and current == "v1" and version == "v1"


def test_22_json_logs_with_request_id():
    sh("docker", "exec", "dprac-app", "python", "-c",
       "import urllib.request as u; u.urlopen(u.Request('http://127.0.0.1:8000/healthz', "
       "headers={'X-Request-ID': 'log-demo-1'}))")
    logs = sh("docker", "logs", "dprac-app").stdout + sh("docker", "logs", "dprac-app").stderr
    line = next(l for l in logs.splitlines() if '"request_id": "log-demo-1"' in l)
    data = json.loads(line)
    data["duration_ms"] = "<ms>"
    save("22_log.txt", json.dumps(data, ensure_ascii=False))
    assert data["path"] == "/healthz" and data["status"] == 200


def test_22_health_vs_ready():
    """DB를 멈추면 healthz(프로세스)는 200, readyz(의존성)는 503."""
    probe = ("import urllib.request as u, urllib.error as e\n"
             "for p in ('/healthz', '/readyz'):\n"
             "    try: r = u.urlopen('http://127.0.0.1:8000' + p, timeout=10); print(p, r.status, r.read().decode())\n"
             "    except e.HTTPError as x: print(p, x.code, x.read().decode())\n")
    sh("docker", "compose", "stop", "db")
    try:
        out = sh("docker", "exec", "dprac-app", "python", "-c", probe).stdout.strip()
    finally:
        sh("docker", "compose", "start", "db")
    save("22_health.txt", "(DB 컨테이너 중지 상태)\n" + out)
    assert "/healthz 200" in out and "/readyz 503" in out
    Path(ROOT / ".deploy").exists()
