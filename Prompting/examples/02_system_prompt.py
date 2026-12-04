"""시스템 프롬프트를 조립한다. 바뀌지 않는 규칙과 요청마다 바뀌는 값을 나눈다."""
from examples.fake_claude import MODEL, FakeClaude, message

ROLE = "너는 쇼핑몰 고객 문의에 답하는 상담원이다."
RULES = [
    ("환불 기간은 수령 후 7일이다.", "정책이 바뀌면 이 줄만 고친다."),
    ("답은 세 문장 이하로 쓴다.", "모바일 채팅 창에서 한눈에 읽히게 하려고."),
    ("주문 번호가 없으면 먼저 묻는다.", "번호 없이 추측하면 다른 주문을 안내할 수 있다."),
]


def system_prompt() -> str:
    """규칙마다 이유를 함께 적는다. 이유가 있으면 비슷한 상황에도 일반화하기 쉽다."""
    lines = [ROLE, "", "<rules>"]
    lines += [f"- {rule} (이유: {why})" for rule, why in RULES]
    return "\n".join(lines + ["</rules>"])


def ask(client, user_text: str, user_name: str):
    # 사용자 이름처럼 요청마다 바뀌는 값은 시스템이 아니라 user 턴에 넣는다(캐시 접두사 유지)
    return client.messages.create(model=MODEL, max_tokens=512, system=system_prompt(),
                                  messages=[{"role": "user", "content": f"<customer>{user_name}</customer>\n{user_text}"}])


if __name__ == "__main__":
    fake = FakeClaude(message("[가상 응답] 주문 번호를 알려 주면 확인하겠다."),
                      message("[가상 응답] 주문 번호를 알려 주면 확인하겠다."))
    ask(fake.client, "환불돼요?", "김")
    ask(fake.client, "교환은요?", "이")
    a, b = fake.requests
    print(a["system"])
    print("두 요청의 system이 같은가:", a["system"] == b["system"])
    print("user 턴 첫 줄:", [r["messages"][0]["content"].splitlines()[0] for r in (a, b)])
