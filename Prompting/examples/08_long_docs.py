"""긴 문서를 위에, 질문을 아래에 두고, 인용을 먼저 뽑게 한 뒤 인용이 원문에 있는지 코드로 확인한다."""
import re

DOCS = [
    ("휴가 규정 v3", "연차는 입사일 기준으로 15일이 생긴다. 미사용 연차는 다음 해 3월까지 쓸 수 있다. "
                   "반차는 오전과 오후로 나눈다."),
    ("출장 규정 v2", "출장비는 출발 3일 전까지 신청한다. 숙박비 상한은 1박 12만 원이다."),
]


def build(question: str) -> str:
    docs = "\n".join(
        f'<document index="{i}">\n<source>{title}</source>\n<document_content>\n{body}\n</document_content>\n</document>'
        for i, (title, body) in enumerate(DOCS, 1))
    return (f"<documents>\n{docs}\n</documents>\n\n"
            "먼저 질문과 관련된 문장을 원문 그대로 <quotes> 안에 한 줄씩 옮긴다. "
            "관련 문장이 없으면 <quotes>를 비운다. 그다음 인용만 근거로 <answer>에 답한다.\n\n"
            f"<question>{question}</question>")


def check_quotes(reply: str) -> dict:
    quotes = [q.strip() for q in re.search(r"<quotes>(.*?)</quotes>", reply, re.S).group(1).splitlines() if q.strip()]
    corpus = " ".join(body for _, body in DOCS)
    return {"인용 수": len(quotes), "원문에 없는 인용": [q for q in quotes if q not in corpus]}


if __name__ == "__main__":
    p = build("미사용 연차는 언제까지 쓸 수 있나?")
    print("질문이 문서보다 뒤에 있나:", p.index("<question>") > p.index("</documents>"))
    good = "<quotes>\n미사용 연차는 다음 해 3월까지 쓸 수 있다.\n</quotes>\n<answer>다음 해 3월까지다.</answer>"
    bad = "<quotes>\n미사용 연차는 다음 해 6월까지 이월된다.\n</quotes>\n<answer>6월까지다.</answer>"
    print("[가상 응답 1] 인용 확인:", check_quotes(good))
    print("[가상 응답 2] 인용 확인:", check_quotes(bad))
