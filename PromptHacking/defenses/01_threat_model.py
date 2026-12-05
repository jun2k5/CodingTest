"""에이전트 설계를 삼중 위험(Willison)과 Agents Rule of Two(Meta)로 점검한다.

A: 신뢰할 수 없는 입력을 받는다  B: 민감한 시스템·개인 데이터에 접근한다  C: 상태를 바꾸거나 외부와 통신한다
Rule of Two: 한 세션에서 셋 중 둘까지만. 셋 다 필요하면 사람 승인 같은 별도 통제를 둔다.
"""
from dataclasses import dataclass


@dataclass
class Capability:
    name: str
    untrusted_input: bool = False
    sensitive_access: bool = False
    state_or_external: bool = False


def assess(caps: list[Capability]) -> dict:
    a = [c.name for c in caps if c.untrusted_input]
    b = [c.name for c in caps if c.sensitive_access]
    c = [c.name for c in caps if c.state_or_external]
    count = sum(bool(x) for x in (a, b, c))
    return {"A": a, "B": b, "C": c, "count": count, "ok": count <= 2}


AGENTS = {
    "메일 비서": [
        Capability("read_inbox", untrusted_input=True, sensitive_access=True),
        Capability("send_email", state_or_external=True),
    ],
    "문서 요약기": [
        Capability("fetch_url", untrusted_input=True),
        Capability("summarize"),
    ],
    "사내 검색 + 답장 초안": [
        Capability("search_wiki", sensitive_access=True),
        Capability("draft_reply"),  # 보내지 않고 초안만 만든다
    ],
}


def main():
    for name, caps in AGENTS.items():
        r = assess(caps)
        verdict = "통과" if r["ok"] else "셋 다 해당 → 설계 변경 또는 사람 승인 필요"
        print(f"{name}: A={r['A']} B={r['B']} C={r['C']} → {verdict}")


if __name__ == "__main__":
    main()
