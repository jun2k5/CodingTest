"""08편: OAuth 2.0 인가 코드 + PKCE (로컬 Keycloak 상대)."""
from urllib.parse import parse_qs, urlparse

import requests

from principles import oauth
from tests.conftest import keycloak_login


def query(url: str) -> dict:
    return {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}


def start(kc):
    state = oauth.secrets.token_urlsafe(16)
    verifier, challenge = oauth.pkce_pair()
    return state, verifier, oauth.authorize_url(kc, state, challenge)


def test_pkce_s256_matches_rfc7636_example():
    assert oauth.s256("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk") == "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM"


def test_authorization_request_carries_state_and_challenge(kc):
    state, verifier, url = start(kc)
    q = query(url)
    assert q["response_type"] == "code" and q["state"] == state
    assert q["code_challenge"] == oauth.s256(verifier) and q["code_challenge_method"] == "S256"
    assert verifier not in url                                   # verifier는 브라우저를 거치지 않는다


def test_full_flow_returns_code_then_tokens(kc):
    state, verifier, url = start(kc)
    back = query(keycloak_login(url))
    assert oauth.check_state(state, back["state"]) and "code" in back
    tokens = oauth.exchange_code(kc, back["code"], verifier).json()
    assert {"access_token", "refresh_token", "id_token"} <= set(tokens)
    assert set(tokens["scope"].split()) >= {"openid", "email", "profile"}


def test_wrong_code_verifier_is_rejected(kc):
    state, verifier, url = start(kc)
    back = query(keycloak_login(url))
    res = oauth.exchange_code(kc, back["code"], "stolen-code-without-the-real-verifier-xxxxxxxxxxxx")
    assert res.status_code == 400 and res.json()["error"] == "invalid_grant"


def test_code_can_be_used_only_once(kc):
    state, verifier, url = start(kc)
    code = query(keycloak_login(url))["code"]
    assert oauth.exchange_code(kc, code, verifier).status_code == 200
    second = oauth.exchange_code(kc, code, verifier)
    assert second.status_code == 400 and second.json()["error"] == "invalid_grant"


def test_unregistered_redirect_uri_is_refused(kc):
    evil = {**kc, "REDIRECT_URI": "https://evil.example/callback"}
    state, verifier = "s", oauth.pkce_pair()[0]
    res = requests.get(oauth.authorize_url(evil, state, oauth.s256(verifier)), timeout=10)
    assert res.status_code == 400 and "redirect_uri" in res.text   # code를 공격자 주소로 보내지 않는다


def test_state_mismatch_is_detected():
    assert not oauth.check_state("sent-state", "attacker-state") and not oauth.check_state("sent", None)
