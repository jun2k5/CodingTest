"""03·04편 원리 구현 — 학습용, 실무 사용 금지. 실무에서는 Django 세션 프레임워크를 쓴다."""
import base64
import hashlib
import hmac
import json
import secrets
import time


class SessionStore:
    """서버 쪽 세션 저장소. 쿠키에는 추측할 수 없는 id만, 데이터는 서버에."""

    def __init__(self, ttl: int = 7200):
        self.ttl, self.data = ttl, {}

    def create(self, payload: dict) -> str:
        sid = secrets.token_urlsafe(32)                # 256비트 난수: 추측·순회 불가
        self.data[sid] = {"payload": payload, "expires": time.time() + self.ttl}
        return sid

    def get(self, sid: str) -> dict | None:
        item = self.data.get(sid)
        if item is None or item["expires"] < time.time():
            self.data.pop(sid, None)
            return None
        return item["payload"]

    def destroy(self, sid: str) -> None:
        self.data.pop(sid, None)

    def rotate(self, sid: str) -> str:
        """로그인 같은 권한 변화 때 id를 새로 발급한다(세션 고정 방어, 04편)."""
        payload = self.get(sid) or {}
        self.destroy(sid)
        return self.create(payload)


def set_cookie_header(name: str, value: str, max_age: int) -> str:
    return f"{name}={value}; Max-Age={max_age}; Path=/; HttpOnly; Secure; SameSite=Lax"


def sign(payload: dict, key: bytes) -> str:
    """쿠키 자체에 데이터를 담는 방식: 내용은 보이지만 서명 때문에 고칠 수 없다."""
    body = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode()
    mac = hmac.new(key, body.encode(), hashlib.sha256).hexdigest()
    return f"{body}.{mac}"


def unsign(value: str, key: bytes) -> dict | None:
    body, _, mac = value.rpartition(".")
    expected = hmac.new(key, body.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(mac, expected):
        return None
    return json.loads(base64.urlsafe_b64decode(body))


def naive_login(store: SessionStore, sid: str, user: str) -> str:
    """나쁜 예: 로그인 전 세션 id를 그대로 쓴다 → 공격자가 심어 둔 id가 로그인된 세션이 된다."""
    store.data.setdefault(sid, {"payload": {}, "expires": time.time() + store.ttl})
    store.data[sid]["payload"]["user"] = user
    return sid


def safe_login(store: SessionStore, sid: str, user: str) -> str:
    new_sid = store.rotate(sid)
    store.data[new_sid]["payload"]["user"] = user
    return new_sid


def issue_csrf_token(session: dict) -> str:
    """동기화 토큰: 세션에 저장해 두고, 폼·헤더로 돌아온 값과 비교한다."""
    session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


def check_csrf(session: dict, submitted: str | None) -> bool:
    return bool(submitted) and hmac.compare_digest(session.get("csrf", ""), submitted)
