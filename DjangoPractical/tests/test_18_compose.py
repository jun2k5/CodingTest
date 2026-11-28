"""18편: docker compose로 앱·DB·저장소·Nginx 띄우기."""
import time
import urllib.error
import urllib.request

import pytest

from tests.conftest import save
from tests.dockerutil import sh

pytestmark = pytest.mark.docker
BASE = "http://127.0.0.1:18080"


def get(path: str, headers: dict | None = None):
    req = urllib.request.Request(BASE + path, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


@pytest.fixture(scope="module", autouse=True)
def stack():
    env = {"APP_VERSION": "local"}
    sh("docker", "compose", "--profile", "app", "build", "-q", "app", env=env)
    sh("docker", "compose", "--profile", "app", "run", "--rm", "app", "python", "manage.py", "migrate",
       "--noinput", "-v", "0", env=env)
    sh("docker", "compose", "--profile", "app", "run", "--rm", "app", "python", "manage.py", "setup_bucket",
       env=env)
    sh("docker", "compose", "--profile", "app", "up", "-d", "app", "nginx", env=env)
    for _ in range(60):
        if sh("docker", "inspect", "--format", "{{.State.Health.Status}}", "dprac-app").stdout.strip() == "healthy":
            break
        time.sleep(1)
    yield
    sh("docker", "compose", "--profile", "app", "stop", "app", "nginx", check=False)


def test_services_running():
    out = sh("docker", "compose", "--profile", "app", "ps", "--format", "{{.Service}} {{.State}}").stdout
    rows = sorted(out.split("\n"))
    save("18_ps.txt", "\n".join(r for r in rows if r))
    assert all(f"{s} running" in out for s in ("app", "db", "nginx", "s3"))


def test_readyz_through_nginx():
    code, headers, body = get("/readyz")
    save("18_readyz.txt", f"GET /readyz (nginx:18080 → app:8000)\nHTTP {code}\n{body.decode()}")
    assert code == 200 and b'"db": "ok"' in body and b'"storage": "ok"' in body


def test_static_served_by_nginx():
    code, headers, _ = get("/static/rest_framework/css/default.css")
    api_code, api_headers, _ = get("/api/v1/posts/")
    lines = [f"GET /static/rest_framework/css/default.css → {code}, Server={headers.get('Server')}, "
             f"X-Request-ID={'있음' if 'X-Request-ID' in headers else '없음(Django를 거치지 않음)'}",
             f"GET /api/v1/posts/ → {api_code}, X-Request-ID={'있음' if 'X-Request-ID' in api_headers else '없음'}"]
    save("18_static.txt", "\n".join(lines))
    assert code == 200 and "X-Request-ID" not in headers and "X-Request-ID" in api_headers


def test_request_id_passed_from_nginx():
    _, headers, _ = get("/healthz", {"X-Request-ID": "trace-abc-123"})
    assert headers["X-Request-ID"] == "trace-abc-123"


def test_debug_off_in_container():
    code, headers, body = get("/api/v1/nope/")
    save("18_404.txt", f"GET /api/v1/nope/ → {code}, Content-Type={headers.get('Content-Type')}, "
                       f"본문 {len(body)}바이트, 디버그 페이지={'예' if b'Traceback' in body or b'URLconf' in body else '아니오'}")
    assert code == 404 and b"URLconf" not in body
