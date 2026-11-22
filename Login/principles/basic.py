"""02편 원리 구현 — 학습용, 실무 사용 금지. 실무에서는 DRF BasicAuthentication 등 검증된 구현을 쓴다."""
import base64


def make_header(username: str, password: str) -> str:
    token = base64.b64encode(f"{username}:{password}".encode()).decode()
    return f"Basic {token}"


def parse_header(value: str) -> tuple[str, str] | None:
    """'Basic base64(user:pass)'를 풀어 (user, pass). 암호화가 아니라 인코딩이라 누구나 풀 수 있다."""
    scheme, _, token = value.partition(" ")
    if scheme.lower() != "basic" or not token:
        return None
    try:
        decoded = base64.b64decode(token, validate=True).decode()
    except (ValueError, UnicodeDecodeError):
        return None
    username, sep, password = decoded.partition(":")   # 비밀번호에는 ':'가 들어갈 수 있다. 첫 ':'에서만 나눈다
    return (username, password) if sep else None
