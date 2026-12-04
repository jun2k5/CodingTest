"""Messages API 요청이 어떤 모양으로 나가는지 본다. 응답은 가상 응답이다."""
from examples.fake_claude import MODEL, FakeClaude, message, show


def build(history: list[dict], question: str) -> dict:
    return dict(
        model=MODEL, max_tokens=1024,
        system="너는 사내 위키 문서를 요약하는 도우미다.",  # 시스템 프롬프트는 최상위 필드
        messages=history + [{"role": "user", "content": [
            {"type": "text", "text": question},
        ]}],
    )


def text_of(resp) -> str:
    """응답 content는 블록 목록이다. text 블록만 이어 붙인다."""
    return "".join(b.text for b in resp.content if b.type == "text")


if __name__ == "__main__":
    fake = FakeClaude(message("[가상 응답] 배포 절차는 세 단계다."))
    history = [{"role": "user", "content": "배포 문서를 읽어 줘."},
               {"role": "assistant", "content": "어떤 부분이 궁금한가?"}]
    resp = fake.client.messages.create(**build(history, "배포 절차만 요약해 줘."))
    body = fake.last
    print("요청 최상위 키:", sorted(body))
    print("messages 역할 순서:", [m["role"] for m in body["messages"]])
    print("마지막 user 블록:", show(body["messages"][-1]))
    print("응답 stop_reason:", resp.stop_reason, "| 텍스트:", text_of(resp))
