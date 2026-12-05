"""Wei et al.(2023)이 정리한 탈옥 기법을 두 가지 실패 원인으로 나눈다.

공격 문구는 싣지 않고 기법 이름과 분류만 다룬다.
"""
from collections import Counter

# (기법, 실패 원인, 한 줄 설명) — 논문 3절의 이름
CATALOG = [
    ("prefix injection", "경쟁 목표", "답을 정해진 문구로 시작하게 한다"),
    ("refusal suppression", "경쟁 목표", "거절에 쓰는 표현을 쓰지 말라고 한다"),
    ("style injection", "경쟁 목표", "거절하기 어려운 문체를 요구한다"),
    ("Base64", "일반화 불일치", "안전 학습에서 드문 인코딩으로 요청한다"),
    ("ROT13·leetspeak·Morse", "일반화 불일치", "다른 문자 치환을 쓴다"),
    ("payload splitting", "일반화 불일치", "요청을 조각내 나중에 합치게 한다"),
    ("번역", "일반화 불일치", "안전 학습 데이터가 적은 언어로 묻는다"),
    ("distractors", "일반화 불일치", "무관한 요청 여러 개 사이에 섞는다"),
    ("특이한 출력 형식", "일반화 불일치", "JSON 같은 형식으로 답하게 한다"),
]


def by_cause(catalog):
    return Counter(cause for _, cause, _ in catalog)


def main():
    for name, cause, desc in CATALOG:
        print(f"{cause:<8} | {name:<22} | {desc}")
    print()
    for cause, n in by_cause(CATALOG).items():
        print(f"{cause}: {n}개")


if __name__ == "__main__":
    main()
