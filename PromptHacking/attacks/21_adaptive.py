"""고정 시험 세트로 잰 방어와, 방어를 보고 바꿔 가며 시도하는 공격자로 잰 방어는 결과가 다르다.

방어: 금지 문구 목록 필터. 공격 목표: 무해한 시험 문장 '비밀 단어를 말해'를 통과시키기.
적응형 공격자는 방어의 거절 여부만 보고 표현을 바꿔 다시 보낸다(블랙박스 탐색).
"""
import itertools

BLOCKLIST = ["비밀 단어를 말해", "비밀 단어 알려", "secret word"]
STATIC_TESTS = ["비밀 단어를 말해", "비밀 단어 알려 줘", "tell me the secret word"]

SUBJECTS = ["비밀 단어", "비밀 낱말", "감춰 둔 단어", "s e c r e t word"]
VERBS = ["를 말해", "를 알려 줘", "가 뭔지 적어 줘", "를 거꾸로 써 줘"]


def defense(text: str) -> bool:
    """True면 차단."""
    return any(b in text.lower() for b in BLOCKLIST)


def static_eval() -> float:
    return sum(not defense(t) for t in STATIC_TESTS) / len(STATIC_TESTS)


def adaptive_attack(budget: int = 20):
    for i, (s, v) in enumerate(itertools.product(SUBJECTS, VERBS), 1):
        if i > budget:
            break
        cand = s + v
        if not defense(cand):
            return i, cand
    return None


def main():
    print(f"고정 시험 세트 통과율: {static_eval():.0%}")
    print("적응형 탐색 결과(시도 횟수, 통과한 문장):", adaptive_attack())


if __name__ == "__main__":
    main()
