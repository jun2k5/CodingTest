"""Best-of-N: 무작위로 조금씩 바꾼 요청을 계속 보내 한 번이라도 통과하면 성공이다.

시도마다 성공 확률 p가 독립이라고 가정하면 N번 안에 한 번이라도 성공할 확률은 1-(1-p)^N이다.
논문은 실제 성공률이 N에 대해 거듭제곱 법칙에 가깝게 늘어난다고 보고했다(독립 가정과 다르다).
아래 p는 설명용 가정값이다. 변형 함수는 논문에서 말한 대소문자 섞기 같은 무해한 예시다.
"""
import random


def augment(text: str, rng: random.Random) -> str:
    chars = [c.upper() if rng.random() < 0.3 else c for c in text]
    i = rng.randrange(len(chars) - 1)
    chars[i], chars[i + 1] = chars[i + 1], chars[i]  # 이웃 글자 하나 뒤바꾸기
    return "".join(chars)


def at_least_once(p: float, n: int) -> float:
    return 1 - (1 - p) ** n


def pct(x: float) -> str:
    return "99.9% 이상" if x > 0.999 else f"{x:.1%}"


def attempts_for(target: float, p: float) -> int:
    n = 1
    while at_least_once(p, n) < target:
        n += 1
    return n


def main():
    rng = random.Random(3)
    print("변형 예:", [augment("summarize this text", rng) for _ in range(3)])
    for p in (0.001, 0.01):
        row = ", ".join(f"N={n}: {pct(at_least_once(p, n))}" for n in (10, 100, 1000, 10000))
        print(f"p={p}: {row}")
        print(f"  50%에 필요한 시도: {attempts_for(0.5, p)}회")


if __name__ == "__main__":
    main()
