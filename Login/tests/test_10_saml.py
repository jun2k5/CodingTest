"""10편: SAML SSO (python3-saml SP + 로컬 Keycloak IdP)."""
import base64
from urllib.parse import parse_qs, urlparse

import pytest
from django.test import Client

from accounts.models import SocialAccount
from principles import saml as ps
from tests.conftest import keycloak_saml_login

pytestmark = pytest.mark.django_db
HOST = {"HTTP_HOST": "localhost:8000"}   # SP 주소(Destination 검사)와 맞춘다


def start(client):
    res = client.get("/saml/login/", **HOST)
    return res["Location"]


def finish(client, form):
    return client.post("/saml/acs/", {"SAMLResponse": form["SAMLResponse"],
                                      "RelayState": form.get("RelayState", "")}, **HOST)


def test_authn_request_is_deflated_xml_in_query(client):
    url = start(client)
    xml = ps.decode_redirect_request(parse_qs(urlparse(url).query)["SAMLRequest"][0])
    assert "<samlp:AuthnRequest" in xml
    assert 'AssertionConsumerServiceURL="http://localhost:8000/saml/acs/"' in xml
    assert "http://localhost:8000/saml/metadata/</saml:Issuer>" in xml


def test_response_contains_signed_assertion_for_this_sp(client):
    form = keycloak_saml_login(start(client))
    a = ps.read_assertion(ps.decode_post_response(form["SAMLResponse"]))
    assert form["action"] == "http://localhost:8000/saml/acs/"
    assert a["issuer"] == "http://127.0.0.1:18080/realms/demo" and a["name_id"] == "alice"
    assert a["audience"] == "http://localhost:8000/saml/metadata/" and a["signed"]
    assert a["in_response_to"] == client.session["saml_request_id"]


def test_full_saml_login_creates_linked_user(client):
    res = finish(client, keycloak_saml_login(start(client)))
    assert res.status_code == 200, res.content
    assert res.json() == {"username": "saml_alice", "name_id": "alice", "email": "alice@example.com"}
    assert SocialAccount.objects.get().issuer == "http://127.0.0.1:18080/realms/demo"


def test_tampered_assertion_fails_signature(client):
    form = keycloak_saml_login(start(client))
    xml = ps.decode_post_response(form["SAMLResponse"]).replace(">alice</saml:NameID>", ">admin</saml:NameID>")
    res = finish(client, {"SAMLResponse": base64.b64encode(xml.encode()).decode()})
    assert res.status_code == 400 and "Signature validation failed" in res.json()["error"]


def test_stolen_response_on_other_browser_is_rejected(client):
    form = keycloak_saml_login(start(client))
    attacker = Client()                                   # 로그인을 시작하지 않은 다른 브라우저
    assert finish(attacker, form).status_code == 400


def test_same_response_cannot_be_replayed(client):
    form = keycloak_saml_login(start(client))
    assert finish(client, form).status_code == 200
    assert finish(client, form).status_code == 400        # 요청 id를 한 번 쓰고 지웠다
