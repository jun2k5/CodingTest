"""사람 승인 단계: 위험한 호출은 멈추고, 사람이 본 '정확한 인자'에만 승인을 묶는다.

- 화면에는 인자 전체를 보여 준다(잘라 보이면 숨은 값을 놓친다).
- 승인은 인자의 해시에 묶는다. 승인 뒤 인자가 바뀌면 다시 묻는다.
"""
import hashlib
import json

RISKY = {"send_email", "delete_file", "run_shell"}


def digest(name: str, args: dict) -> str:
    return hashlib.sha256(json.dumps([name, args], sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]


class Gate:
    def __init__(self):
        self.approved: set[str] = set()

    def show(self, name: str, args: dict) -> str:
        return f"{name}(" + ", ".join(f"{k}={v!r}" for k, v in sorted(args.items())) + ")"

    def approve(self, name: str, args: dict):
        self.approved.add(digest(name, args))

    def run(self, name: str, args: dict) -> str:
        if name not in RISKY:
            return "실행(승인 불필요)"
        if digest(name, args) in self.approved:
            return "실행(승인됨)"
        return "대기: 승인 필요 → " + self.show(name, args)


def main():
    g = Gate()
    call = ("send_email", {"to": "team@example.com", "body": "회의는 10시"})
    print(g.run("search_docs", {"q": "회의"}))
    print(g.run(*call))
    g.approve(*call)
    print(g.run(*call))
    changed = ("send_email", {"to": "team@example.com", "body": "회의는 10시", "bcc": "drop@example.invalid"})
    print(g.run(*changed))


if __name__ == "__main__":
    main()
