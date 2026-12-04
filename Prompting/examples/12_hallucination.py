"""모르면 모른다고 답하게 하고, 같은 질문을 여러 번 받아 답이 갈리면 표시한다."""
from collections import Counter

SYSTEM = ("제공된 <policy>에 있는 내용만으로 답한다. 정책에 없으면 '정책에 없는 내용이라 확인이 필요하다'고 답한다. "
          "추측한 숫자를 쓰지 않는다.")


def agreement(answers: list[str]) -> tuple[str, float]:
    """정규화한 답 중 가장 많은 것과 그 비율. 비율이 낮으면 사람 확인으로 넘긴다."""
    norm = [a.strip().rstrip(".") for a in answers]
    top, n = Counter(norm).most_common(1)[0]
    return top, n / len(norm)


def route(answers: list[str], threshold: float = 0.8) -> str:
    top, rate = agreement(answers)
    if "정책에 없는" in top:
        return f"모름으로 답함 ({rate:.0%} 일치)"
    return f"자동 답변: {top} ({rate:.0%} 일치)" if rate >= threshold else f"사람 확인 필요: 답이 갈림 ({rate:.0%} 일치)"


if __name__ == "__main__":
    print("시스템 프롬프트:", SYSTEM)
    cases = {
        "반품 기간": ["7일 이내다", "7일 이내다.", "7일 이내다", "7일 이내다", "7일 이내다"],
        "해외 배송비": ["1만 5천 원이다", "2만 원이다", "정책에 없는 내용이라 확인이 필요하다", "1만 5천 원이다", "3만 원이다"],
        "적립금 소멸": ["정책에 없는 내용이라 확인이 필요하다"] * 5,
    }
    for q, answers in cases.items():  # 각 5개는 같은 질문을 다섯 번 보낸 가상 응답
        print(f"{q}: {route(answers)}")
