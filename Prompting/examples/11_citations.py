"""문서에 citations를 켜고, 응답의 인용 위치가 원문과 맞는지 확인해 각주로 바꾼다."""
from examples.fake_claude import MODEL, FakeClaude, message

DOC = "반품은 수령 후 7일 이내에 신청한다. 단순 변심 반품의 왕복 배송비는 고객이 낸다. 불량은 판매자가 낸다."


def request(question: str) -> dict:
    return dict(model=MODEL, max_tokens=1024, messages=[{"role": "user", "content": [
        {"type": "document", "source": {"type": "text", "media_type": "text/plain", "data": DOC},
         "title": "반품 정책", "citations": {"enabled": True}},
        {"type": "text", "text": question}]}])


def render(resp) -> tuple[str, list[str], list[bool]]:
    out, notes, ok = "", [], []
    for b in resp.content:
        if b.type != "text":
            continue
        out += b.text
        for c in b.citations or []:
            notes.append(f"[{len(notes) + 1}] {c.document_title}: \"{c.cited_text}\"")
            out += f"[{len(notes)}]"
            ok.append(DOC[c.start_char_index:c.end_char_index] == c.cited_text)
    return out, notes, ok


if __name__ == "__main__":
    s = DOC.index("단순"); e = DOC.index("낸다.") + 3
    fake = FakeClaude(message(
        "[가상 응답] ",
        {"type": "text", "text": "변심 반품이면 배송비는 고객 부담이다.",
         "citations": [{"type": "char_location", "cited_text": DOC[s:e], "document_index": 0,
                        "document_title": "반품 정책", "start_char_index": s, "end_char_index": e}]}))
    text, notes, ok = render(fake.client.messages.create(**request("변심 반품 배송비는 누가 내요?")))
    print(text); print("\n".join(notes)); print("인용 위치가 원문과 일치:", ok)
    print("요청에 output_config가 있나(citations와 함께 쓰면 400):", "output_config" in fake.last)
