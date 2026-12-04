"""형식·길이를 지시하고, max_tokens로 잘린 응답과 stop_sequences를 처리한다."""
import re

from examples.fake_claude import MODEL, FakeClaude, message

FORMAT = ("답은 마크다운 없이 문단 두 개로 쓴다. 첫 문단은 결론 한 문장, 둘째 문단은 근거 세 문장 이하다. "
          "답이 끝나면 마지막 줄에 END를 쓴다.")


def ask(client, question: str, max_tokens: int = 300):
    return client.messages.create(model=MODEL, max_tokens=max_tokens, system=FORMAT,
                                  stop_sequences=["\nEND"], messages=[{"role": "user", "content": question}])


def ask_until_complete(client, question: str, limits=(300, 1200)):
    """max_tokens에서 잘리면 한도를 올려 다시 묻는다(이어쓰기 대신 새로 받기)."""
    for limit in limits:
        r = ask(client, question, limit)
        if r.stop_reason != "max_tokens":
            return r, limit
    raise RuntimeError("한도를 올려도 잘렸다")


def check(text: str) -> dict:
    paras = [p for p in text.strip().split("\n\n") if p.strip()]
    sentences = [len(re.findall(r"[^.!?]+[.!?]", p)) for p in paras]
    return {"문단 수": len(paras), "문단별 문장 수": sentences, "마크다운": bool(re.search(r"^[#*-] |\*\*", text, re.M))}


if __name__ == "__main__":
    fake = FakeClaude(message("[가상 응답] 인덱스가 필요하다. 조회가", stop_reason="max_tokens"),
                      message("[가상 응답] 인덱스가 필요하다.\n\n조회 조건이 status다. 행이 많다. 정렬도 같은 열이다.",
                              stop_reason="stop_sequence", stop_sequence="\nEND"))
    r, limit = ask_until_complete(fake.client, "orders 테이블에 인덱스가 필요한가?")
    print("요청 수:", len(fake.requests), "| 최종 max_tokens:", limit, "| stop_reason:", r.stop_reason, "| 멈춘 문자열:", repr(r.stop_sequence))
    print("형식 검사:", check(r.content[0].text))
    print("assistant 턴으로 끝나는 요청(prefill)이 있었나:", any(q["messages"][-1]["role"] == "assistant" for q in fake.requests))
