"""13편 원리 구현 — 학습용, 실무 사용 금지. 실제 패스키는 기기(보안 칩)와 브라우저가 만든다.

브라우저 + 인증기(휴대폰·보안 키)가 하는 일을 흉내 내는 소프트웨어 인증기.
- 등록: 사이트(rp_id)별 새 키 쌍을 만들고 공개키만 내보낸다.
- 인증: 서버가 준 challenge와 '지금 접속한 origin'이 담긴 clientData에 개인키로 서명한다.
"""
import base64
import hashlib
import json
import os
import struct

import cbor2
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec

UP, UV, AT = 0x01, 0x04, 0x40     # 사용자 있음, 사용자 확인(지문·PIN), 공개키 포함


def b64url(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def b64url_decode(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


class SoftAuthenticator:
    def __init__(self):
        self.keys = {}            # credential_id → (rp_id, 개인키, 사인 카운터). 개인키는 기기 밖으로 나가지 않는다

    def _client_data(self, kind: str, challenge: str, origin: str) -> bytes:
        # 브라우저가 채운다. origin은 '사용자가 실제로 접속한 사이트'라서 피싱 사이트는 속일 수 없다
        return json.dumps({"type": kind, "challenge": challenge, "origin": origin, "crossOrigin": False}).encode()

    def create(self, options: dict, origin: str) -> dict:
        rp_id = options["rp"]["id"]
        key = ec.generate_private_key(ec.SECP256R1())
        cred_id = os.urandom(16)
        self.keys[cred_id] = [rp_id, key, 0]
        nums = key.public_key().public_numbers()
        cose = cbor2.dumps({1: 2, 3: -7, -1: 1, -2: nums.x.to_bytes(32, "big"), -3: nums.y.to_bytes(32, "big")})
        auth_data = (hashlib.sha256(rp_id.encode()).digest() + bytes([UP | UV | AT]) + struct.pack(">I", 0)
                     + bytes(16) + struct.pack(">H", len(cred_id)) + cred_id + cose)
        att = cbor2.dumps({"fmt": "none", "attStmt": {}, "authData": auth_data})
        return {"id": b64url(cred_id), "rawId": b64url(cred_id), "type": "public-key",
                "response": {"clientDataJSON": b64url(self._client_data("webauthn.create", options["challenge"], origin)),
                             "attestationObject": b64url(att)},
                "clientExtensionResults": {}}

    def get(self, options: dict, origin: str, rp_id: str | None = None, counter_override: int | None = None) -> dict:
        cred_id = b64url_decode(options["allowCredentials"][0]["id"]) if options.get("allowCredentials") \
            else next(iter(self.keys))
        key_rp, key, count = self.keys[cred_id]
        count = count + 1 if counter_override is None else counter_override
        self.keys[cred_id][2] = count
        client_data = self._client_data("webauthn.get", options["challenge"], origin)
        auth_data = hashlib.sha256((rp_id or key_rp).encode()).digest() + bytes([UP | UV]) + struct.pack(">I", count)
        sig = key.sign(auth_data + hashlib.sha256(client_data).digest(), ec.ECDSA(hashes.SHA256()))
        return {"id": b64url(cred_id), "rawId": b64url(cred_id), "type": "public-key",
                "response": {"clientDataJSON": b64url(client_data), "authenticatorData": b64url(auth_data),
                             "signature": b64url(sig), "userHandle": None},
                "clientExtensionResults": {}}
