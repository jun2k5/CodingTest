"""08편 원리 구현 — 학습용, 실무 사용 금지. 실무에서는 Authlib 같은 검증된 OAuth 클라이언트를 쓴다(09편).

인가 코드 + PKCE 흐름을 HTTP 요청 그대로 보인다.
"""
import base64
import hashlib
import hmac
import secrets
from urllib.parse import urlencode

import requests


def pkce_pair() -> tuple[str, str]:
    """code_verifier(비밀, 클라이언트가 보관)와 code_challenge(공개, 인가 요청에 실음)."""
    verifier = secrets.token_urlsafe(48)
    return verifier, s256(verifier)


def s256(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode()


def authorize_url(cfg: dict, state: str, challenge: str, scope: str = "openid email profile") -> str:
    base = f"{cfg['BASE']}/realms/{cfg['REALM']}/protocol/openid-connect/auth"
    return base + "?" + urlencode({
        "response_type": "code",
        "client_id": cfg["CLIENT_ID"],
        "redirect_uri": cfg["REDIRECT_URI"],
        "scope": scope,
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    })


def check_state(expected: str, returned: str | None) -> bool:
    """돌아온 state가 보낸 것과 같아야 한다. 다르면 공격자가 자기 code를 끼워 넣은 것일 수 있다."""
    return bool(returned) and hmac.compare_digest(expected, returned)


def exchange_code(cfg: dict, code: str, verifier: str) -> requests.Response:
    """백엔드 채널: 서버가 code + client_secret + code_verifier로 토큰을 받는다."""
    return requests.post(
        f"{cfg['BASE']}/realms/{cfg['REALM']}/protocol/openid-connect/token",
        data={
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": cfg["REDIRECT_URI"],
            "code_verifier": verifier,
        },
        auth=(cfg["CLIENT_ID"], cfg["CLIENT_SECRET"]),
        timeout=10,
    )
