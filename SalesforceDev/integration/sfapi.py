"""14~19편: 외부 시스템 역할을 하는 Python에서 Salesforce REST API를 부르는 최소 도우미(표준 라이브러리만 사용).

인증: 실습에서는 sf CLI가 저장한 스크래치 org 세션(access token)을 빌려 쓴다.
운영 연동은 External Client App(또는 Connected App)의 OAuth 2.0 Client Credentials 흐름으로
연동 전용 사용자 권한의 토큰을 받는다(14편). 토큰은 절대 출력하거나 파일에 쓰지 않는다.
"""
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
API = "v67.0"
SF = "sf.cmd" if sys.platform == "win32" else "sf"


@dataclass
class Session:
    instance_url: str
    access_token: str

    def __repr__(self):  # 실수로 출력해도 토큰이 보이지 않게
        return f"Session({self.instance_url}, token=***)"


def session(alias: str = "sfdev") -> Session:
    def run(*args):
        p = subprocess.run([SF, *args, "--target-org", alias, "--json"], capture_output=True,
                           text=True, encoding="utf-8")
        return json.loads(p.stdout)["result"]
    # sf CLI는 org display에서 토큰을 [REDACTED]로 가린다. 토큰은 전용 명령으로만 받는다(14편).
    instance_url = run("org", "display")["instanceUrl"]
    token = run("org", "auth", "show-access-token", "--no-prompt")["accessToken"]
    return Session(instance_url, token)


class ApiError(Exception):
    def __init__(self, status: int, body):
        super().__init__(f"HTTP {status}: {body}")
        self.status, self.body = status, body


def call(s: Session, method: str, path: str, body=None, raw: bytes | None = None,
         content_type: str = "application/json", accept: str = "application/json"):
    """path가 /로 시작하면 그대로, 아니면 /services/data/v67.0/ 뒤에 붙인다. (status, 본문)을 돌려준다."""
    url = s.instance_url + (path if path.startswith("/") else f"/services/data/{API}/{path}")
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": f"Bearer {s.access_token}", "Content-Type": content_type, "Accept": accept})
    try:
        with urllib.request.urlopen(req, timeout=60) as res:
            text = res.read().decode()
            return res.status, (json.loads(text) if text and accept == "application/json" else text)
    except urllib.error.HTTPError as e:
        text = e.read().decode()
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            parsed = text
        raise ApiError(e.code, parsed) from None


def call_with_retry(s: Session, method: str, path: str, body=None, attempts: int = 4, base_delay: float = 1.0,
                    log=print):
    """일시적 오류(5xx, 잠금 경합)만 지수 백오프로 다시 시도한다(19편). 4xx 입력 오류는 바로 실패."""
    for i in range(1, attempts + 1):
        try:
            return call(s, method, path, body)
        except ApiError as e:
            transient = e.status >= 500 or "UNABLE_TO_LOCK_ROW" in json.dumps(e.body)
            if not transient or i == attempts:
                raise
            delay = base_delay * (2 ** (i - 1))
            log(f"재시도 {i}/{attempts - 1}: HTTP {e.status}, {delay:.0f}초 대기")
            time.sleep(delay)


def save(name: str, lines: list[str]) -> None:
    OUT.mkdir(exist_ok=True)
    (OUT / name).write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    print("\n".join(lines))
