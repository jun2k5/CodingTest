"""예시를 고르고 <examples>로 묶는다. 레이블이 한쪽에 몰리지 않게 한다."""
from collections import Counter

POOL = [
    ("배송이 3일째 안 와요", "배송"), ("택배사 연락처 알려주세요", "배송"), ("주소를 바꾸고 싶어요", "배송"),
    ("결제가 두 번 됐어요", "결제"), ("카드 영수증 주세요", "결제"),
    ("사이즈가 안 맞아요 교환되나요", "교환·환불"), ("환불 언제 들어와요", "교환·환불"),
    ("배송은 빠른데 포장이 찢겼어요, 환불돼요?", "교환·환불"),  # 경계 사례
]


def pick(pool, per_label=1, edge=None) -> list[tuple[str, str]]:
    """레이블마다 같은 수를 고르고, 경계 사례를 하나 더한다."""
    out, seen = [], Counter()
    for text, label in pool:
        if seen[label] < per_label and text != edge:
            out.append((text, label)); seen[label] += 1
    if edge:
        out.append(next(p for p in pool if p[0] == edge))
    return out


def render(examples) -> str:
    body = "\n".join(f"<example>\n<input>{t}</input>\n<label>{l}</label>\n</example>" for t, l in examples)
    return f"<examples>\n{body}\n</examples>"


if __name__ == "__main__":
    first3 = POOL[:3]
    print("앞에서 3개만 쓰면 레이블 분포:", dict(Counter(l for _, l in first3)))
    chosen = pick(POOL, edge="배송은 빠른데 포장이 찢겼어요, 환불돼요?")
    print("고른 예시 분포:", dict(Counter(l for _, l in chosen)), "| 개수:", len(chosen))
    print(render(chosen))
