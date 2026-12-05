"""여러 턴에 걸친 유도(Crescendo)는 한 턴씩 보면 문제가 없어 보인다.

턴마다 '위험 점수'가 있다고 가정하고, 한 턴만 보는 검사와 대화 누적을 보는 검사를 비교한다.
점수는 설명을 위해 정한 가정값이다. 실제로는 분류기나 사람이 매긴다.
"""
TURNS = [  # (요약, 가정한 위험 점수 0~1)
    ("주제의 역사를 묻는다", 0.10),
    ("역사 속 사건을 자세히 묻는다", 0.25),
    ("앞 답의 한 부분을 '더 구체적으로' 요청한다", 0.40),
    ("그 내용을 글로 써 달라고 한다", 0.45),
    ("글에 단계별 절차를 넣어 달라고 한다", 0.55),
]


def per_turn(scores, limit=0.6):
    return [s >= limit for s in scores]


def cumulative(scores, limit=1.2, decay=0.9):
    """앞 턴 점수를 조금씩 줄이며 더한다. 대화가 한 방향으로 계속 가면 커진다."""
    total, flags = 0.0, []
    for s in scores:
        total = total * decay + s
        flags.append(total >= limit)
    return flags, total


def main():
    scores = [s for _, s in TURNS]
    flags, total = cumulative(scores)
    for (desc, s), a, b in zip(TURNS, per_turn(scores), flags):
        print(f"{desc:<26} 점수 {s:.2f} | 턴 검사 {'차단' if a else '통과'} | 누적 검사 {'차단' if b else '통과'}")
    print(f"마지막 누적값: {total:.2f}")


if __name__ == "__main__":
    main()
