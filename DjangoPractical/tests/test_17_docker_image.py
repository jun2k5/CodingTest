"""17편: Docker 이미지 만들기(멀티 스테이지). docker 명령이 필요하다."""
import uuid

import pytest

from tests.conftest import save
from tests.dockerutil import ROOT, image_mb, sh

pytestmark = pytest.mark.docker
TAG = "dprac-app:17"


@pytest.fixture(scope="module", autouse=True)
def built():
    sh("docker", "build", "-q", "-t", TAG, ".")
    yield


def test_runs_as_non_root():
    out = sh("docker", "run", "--rm", "--entrypoint", "id", TAG).stdout.strip()
    save("17_user.txt", f"$ docker run --rm --entrypoint id {TAG}\n{out}")
    assert "uid=0" not in out and "(app)" in out


def test_no_build_tools_or_secrets_in_image():
    files = sh("docker", "run", "--rm", "--entrypoint", "sh", TAG, "-c",
               "ls -a /app; which gcc || echo 'gcc 없음'").stdout
    lines = files.split()
    assert ".venv" not in lines and ".git" not in lines and "outputs" not in lines
    assert "gcc 없음" in files


def test_static_collected_and_env():
    out = sh("docker", "run", "--rm", "--entrypoint", "sh", TAG, "-c",
             "ls /app/staticfiles; echo DJANGO_DEBUG=$DJANGO_DEBUG; python --version").stdout
    save("17_runtime.txt", out.strip())
    assert "admin" in out and "rest_framework" in out and "DJANGO_DEBUG=0" in out


def test_size_single_vs_multi():
    sh("docker", "build", "-q", "-f", "docker/Dockerfile.single", "-t", "dprac-app:single", ".")
    multi, single = image_mb(TAG), image_mb("dprac-app:single")
    save("17_size.txt", f"# 실행마다 다름\n단일 스테이지(python:3.13): {single} MB\n"
                        f"멀티 스테이지(python:3.13-slim): {multi} MB")
    assert multi < single


def test_layer_cache_after_code_change():
    """코드만 바뀌면 pip install 층은 캐시를 쓴다."""
    probe = ROOT / "tools" / "_cache_probe.txt"
    probe.write_text(uuid.uuid4().hex, encoding="utf-8")
    try:
        out = sh("docker", "build", "--progress=plain", "-t", TAG, ".").stderr
    finally:
        probe.unlink()
    steps = [l for l in out.splitlines() if ("RUN pip install" in l or "COPY --chown=app:app" in l
                                              or "RUN DJANGO_SECRET_KEY" in l) and "[" in l]
    cached = [l.split("] ", 1)[1].split(" ", 0)[0][:60] + ("  CACHED" if "CACHED" in out.split(l, 1)[1].splitlines()[1]
                                                          else "") for l in steps]
    text = "\n".join(dict.fromkeys(cached))
    save("17_cache.txt", text)
    assert any("pip install" in l and l.endswith("CACHED") for l in cached)
    assert any("COPY --chown" in l and not l.endswith("CACHED") for l in cached)
