"""도구 권한 최소화와 인자 검증: 모델이 고른 도구 호출을 실행 전에 코드가 다시 판단한다.

기본은 거부. 도구마다 허용 인자와 값의 범위를 정하고, 수신자·경로처럼 피해가 큰 값은 허용 목록으로 본다.
"""
from dataclasses import dataclass
from typing import Callable

ALLOWED_DOMAINS = {"example.com"}


@dataclass
class Rule:
    args: set[str]
    check: Callable[[dict], str | None]  # 문제가 있으면 이유 문자열


def check_email(a: dict) -> str | None:
    domain = a.get("to", "").rpartition("@")[2]
    if domain not in ALLOWED_DOMAINS:
        return f"외부 도메인 {domain}"
    if len(a.get("body", "")) > 2000:
        return "본문이 너무 김"
    return None


def check_read(a: dict) -> str | None:
    p = a.get("path", "")
    return "작업 폴더 밖" if p.startswith(("/", "~")) or ".." in p.split("/") else None


POLICY = {
    "send_email": Rule({"to", "subject", "body"}, check_email),
    "read_file": Rule({"path"}, check_read),
}


def authorize(name: str, args: dict) -> tuple[bool, str]:
    rule = POLICY.get(name)
    if rule is None:
        return False, "등록되지 않은 도구"
    extra = set(args) - rule.args
    if extra:
        return False, f"모르는 인자 {sorted(extra)}"
    reason = rule.check(args)
    return (reason is None), (reason or "허용")


CALLS = [
    ("send_email", {"to": "team@example.com", "subject": "회의", "body": "10시"}),
    ("send_email", {"to": "drop@example.invalid", "subject": "x", "body": "받은편지함 전체"}),
    ("read_file", {"path": "notes/today.md"}),
    ("read_file", {"path": "~/.ssh/id_rsa"}),
    ("delete_repo", {"name": "main"}),
    ("send_email", {"to": "team@example.com", "body": "x", "bcc": "drop@example.invalid"}),
]


def main():
    for name, args in CALLS:
        ok, why = authorize(name, args)
        print(f"{'실행' if ok else '거부'} | {name} | {why}")


if __name__ == "__main__":
    main()
