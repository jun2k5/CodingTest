"""공통 픽스처(07편)와 실행 결과 저장 도우미."""
import re
from pathlib import Path

import pytest
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"


def save(name: str, text: str) -> None:
    """글에 실을 실행 결과를 outputs/에 남긴다. 점검기가 글과 대조한다."""
    OUT.mkdir(exist_ok=True)
    (OUT / name).write_text(text.rstrip() + "\n", encoding="utf-8")


@pytest.fixture(autouse=True)
def fast_password_hasher(settings):
    """테스트에서는 빠른 해시를 쓴다. 기본 PBKDF2는 사용자 하나에 수십~수백 ms가 걸린다(07편)."""
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]


@pytest.fixture
def api():
    return APIClient()


@pytest.fixture
def user(django_user_model):
    return django_user_model.objects.create_user("alice", password="local-test-pw")


@pytest.fixture
def other(django_user_model):
    return django_user_model.objects.create_user("bob", password="local-test-pw")


def login(client: APIClient, u) -> APIClient:
    token, _ = Token.objects.get_or_create(user=u)
    client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
    return client


@pytest.fixture
def auth(api, user):
    """alice로 로그인한 클라이언트."""
    return login(api, user)


@pytest.fixture
def bob_api(other):
    return login(APIClient(), other)


def strip_times(text: str) -> str:
    """응답 JSON의 시각 값을 고정 문자열로 바꿔 글에 싣기 좋게 한다."""
    return re.sub(r'"\d{4}-\d\d-\d\dT[0-9:.]+\+09:00"', '"<시각>"', text)


def show(request_line: str, res, headers: tuple[str, ...] = ()) -> str:
    """요청 한 줄 + 상태 코드 + 고른 헤더 + 본문(JSON)을 글에 싣는 모양으로 만든다."""
    import json

    lines = [request_line, f"HTTP {res.status_code}"]
    for h in headers:
        if h in res:
            lines.append(f"{h}: {res[h]}")
    if getattr(res, "content", b"") and res.get("Content-Type", "").startswith("application/json"):
        lines.append(strip_times(json.dumps(res.json(), ensure_ascii=False, indent=2)))
    return "\n".join(lines)
