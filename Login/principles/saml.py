"""10편 원리 구현 — 학습용, 실무 사용 금지. 서명 검증이 빠져 있다. 실무에서는 python3-saml(xmlsec)로 검증한다.

SAML 메시지가 실제로 어떻게 생겼는지 풀어 본다.
"""
import base64
import zlib
import xml.etree.ElementTree as ET

NS = {"samlp": "urn:oasis:names:tc:SAML:2.0:protocol", "saml": "urn:oasis:names:tc:SAML:2.0:assertion",
      "ds": "http://www.w3.org/2000/09/xmldsig#"}


def decode_redirect_request(saml_request: str) -> str:
    """HTTP-Redirect 바인딩: AuthnRequest XML을 deflate → base64 → URL 쿼리에 싣는다."""
    return zlib.decompress(base64.b64decode(saml_request), -15).decode()


def decode_post_response(saml_response: str) -> str:
    """HTTP-POST 바인딩: Response XML을 base64로만 감싸 자동 제출 폼에 싣는다."""
    return base64.b64decode(saml_response).decode()


def read_assertion(xml: str) -> dict:
    """단언(Assertion)의 핵심 필드. 서명을 검증하지 않았으므로 이 값을 믿으면 안 된다."""
    root = ET.fromstring(xml)
    a = root.find("saml:Assertion", NS)
    cond = a.find("saml:Conditions", NS)
    return {
        "issuer": a.findtext("saml:Issuer", namespaces=NS),
        "name_id": a.findtext("saml:Subject/saml:NameID", namespaces=NS),
        "audience": cond.findtext("saml:AudienceRestriction/saml:Audience", namespaces=NS),
        "not_on_or_after": cond.get("NotOnOrAfter"),
        "in_response_to": root.get("InResponseTo"),
        "signed": a.find("ds:Signature", NS) is not None,
    }
