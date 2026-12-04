"""작업 종류에 따라 thinking과 effort를 정하고, 응답에서 thinking 블록을 다루는 법을 본다."""
from examples.fake_claude import MODEL, FakeClaude, message

ROUTES = {  # 작업 종류 → effort. 모델 기본값(Opus 5.5는 medium)에 기대지 않고 명시한다
    "분류": "low",
    "요약": "medium",
    "설계 검토": "high",
}


def params(kind: str, prompt: str, show_thinking: bool = False) -> dict:
    thinking = {"type": "adaptive"} | ({"display": "summarized"} if show_thinking else {})
    return dict(model=MODEL, max_tokens=16000, thinking=thinking,
                output_config={"effort": ROUTES[kind]},
                messages=[{"role": "user", "content": prompt}])


def final_text(resp) -> str:
    return "".join(b.text for b in resp.content if b.type == "text")


def next_turn(history: list, resp, follow_up: str) -> list:
    """다음 요청에는 응답 content를 통째로 넣는다. thinking 블록을 빼거나 고치지 않는다."""
    return history + [{"role": "assistant", "content": [b.model_dump(exclude_none=True) for b in resp.content]},
                      {"role": "user", "content": follow_up}]


if __name__ == "__main__":
    reply = message({"type": "thinking", "thinking": "", "signature": "sig-local"},
                    "[가상 응답] 캐시 계층이 두 개라 무효화 순서를 정해야 한다.")
    fake = FakeClaude(reply, message("[가상 응답] 쓰기 시 DB 먼저, 캐시 삭제는 그다음이다."))
    for kind in ROUTES:
        p = params(kind, "...")
        print(f"{kind}: thinking={p['thinking']} effort={p['output_config']['effort']}")
    first = params("설계 검토", "이 캐시 설계에서 위험한 곳을 찾아 줘.")
    r1 = fake.client.messages.create(**first)
    print("응답 블록 종류:", [b.type for b in r1.content], "| thinking 텍스트 길이(display 기본값 omitted):", len(r1.content[0].thinking))
    print("최종 답:", final_text(r1))
    r2 = fake.client.messages.create(**(first | {"messages": next_turn(first["messages"], r1, "쓰기 순서는?")}))
    sent = fake.last["messages"][1]["content"]
    print("두 번째 요청에 thinking 블록이 그대로 있나:", sent[0]["type"] == "thinking" and sent[0]["signature"] == "sig-local")
    print("budget_tokens를 쓴 곳:", "budget_tokens" in str(fake.requests))
