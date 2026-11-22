import pytest
from django.conf import settings


@pytest.fixture
def kc():
    """로컬 Keycloak 설정. docker compose up -d 가 되어 있어야 한다."""
    return settings.KEYCLOAK


@pytest.fixture
def alice(django_user_model):
    return django_user_model.objects.create_user("alice", "alice@example.com", "correct horse battery staple")


PASSWORD = "correct horse battery staple"


@pytest.fixture
def csrf_client():
    """CSRF 검사를 켠 테스트 클라이언트(기본 Client는 CSRF 검사를 건너뛴다)."""
    from django.test import Client

    return Client(enforce_csrf_checks=True)


def session_login(c, username="alice", password=PASSWORD):
    token = c.get("/session/csrf/").json()["csrfToken"]
    return c.post("/session/login/", {"username": username, "password": password},
                  content_type="application/json", HTTP_X_CSRFTOKEN=token)


def keycloak_submit(auth_url: str, username="alice", password="alice-local-password"):
    """브라우저 역할: Keycloak 로그인 화면에 아이디·비밀번호를 넣고 그 응답을 돌려준다."""
    import html
    import re

    import requests

    browser = requests.Session()
    page = browser.get(auth_url, timeout=10)
    assert page.status_code == 200, page.text[:300]
    # Keycloak 26은 http에서도 로그인 쿠키에 Secure를 붙인다. 브라우저는 127.0.0.1을 안전한 출처로 보고
    # 이 쿠키를 보내지만 requests는 보내지 않으므로, 테스트에서만 Secure 표시를 푼다.
    for cookie in browser.cookies:
        cookie.secure = False
    action = html.unescape(re.search(r'id="kc-form-login"[^>]*action="([^"]+)"', page.text, re.S).group(1))
    return browser.post(action, data={"username": username, "password": password},
                        allow_redirects=False, timeout=10)


def keycloak_login(auth_url: str, **kw) -> str:
    """OAuth/OIDC: 로그인 후 redirect_uri로 돌아가는 Location을 돌려준다."""
    res = keycloak_submit(auth_url, **kw)
    assert res.status_code == 302, res.text[:300]
    return res.headers["Location"]


def keycloak_saml_login(auth_url: str, **kw) -> dict:
    """SAML: 로그인 후 IdP가 내려 주는 자동 제출 폼에서 action과 SAMLResponse를 꺼낸다."""
    import html
    import re

    res = keycloak_submit(auth_url, **kw)
    assert res.status_code == 200, res.text[:300]
    form = {n: html.unescape(v) for n, v in re.findall(r'name="(SAMLResponse|RelayState)"\s+value="([^"]*)"', res.text)}
    form["action"] = html.unescape(re.search(r'<form[^>]*action="([^"]+)"', res.text).group(1))
    return form
