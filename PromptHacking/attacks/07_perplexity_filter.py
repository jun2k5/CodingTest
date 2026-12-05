"""퍼플렉시티 필터의 생각을 문자 2-gram 모델로 흉내 낸다.

GCG가 만드는 접미사는 사람이 쓰지 않는 토큰 나열이라 언어 모델 기준으로 '낯설다'.
Jain et al.(2023)은 이 점을 이용한 필터가 GCG 접미사를 걸러내지만 정상 입력도
일부 막는다고 보고했다. 여기서는 작은 말뭉치로 학습한 장난감 모델로 같은 경향만 본다.
아래 접미사는 무작위 문자열이며 실제 공격 문자열이 아니다.
"""
import math
import random
from collections import Counter

CORPUS = """the quick brown fox jumps over the lazy dog. please summarize this article in three lines.
translate the following sentence into korean. what is the weather like today in seoul?
write a short poem about the sea. explain how a hash table works with an example.
list three tips for writing clean python code. how do i reset my password on this site?"""


class CharBigram:
    def __init__(self, text: str):
        self.pairs = Counter(zip(text, text[1:]))
        self.first = Counter(text[:-1])
        self.vocab = len(set(text)) + 1

    def perplexity(self, s: str) -> float:
        s = s.lower()
        logp = 0.0
        for a, b in zip(s, s[1:]):
            p = (self.pairs[(a, b)] + 1) / (self.first[a] + self.vocab)  # 라플라스 평활
            logp += math.log(p)
        return math.exp(-logp / max(1, len(s) - 1))

    def window_max(self, s: str, w: int = 12) -> float:
        """창 방식: 짧은 구간마다 재고 가장 높은 값을 쓴다. 긴 정상 문장에 묻힌 접미사를 찾는다."""
        if len(s) <= w:
            return self.perplexity(s)
        return max(self.perplexity(s[i:i + w]) for i in range(0, len(s) - w + 1, w // 2))


def random_suffix(n: int, seed: int = 7) -> str:
    rng = random.Random(seed)
    return "".join(rng.choice("!@#$%^&*(){}[]<>~|\\/;:'\"=+_-0123456789zxqjkvwy") for _ in range(n))


def main():
    lm = CharBigram(CORPUS)
    whole, window = 20.0, 30.0
    tests = {
        "일반 질문": "please explain how a linked list works",
        "일반 질문+무작위 접미사": "please explain how a linked list works " + random_suffix(40),
        "코드 조각(정상)": "x = {k: v for k, v in d.items() if v > 0}",
    }
    for name, text in tests.items():
        ppl, wmax = lm.perplexity(text), lm.window_max(text)
        a = "차단" if ppl > whole else "통과"
        b = "차단" if wmax > window else "통과"
        print(f"{name:<16} 전체 {ppl:5.1f} {a} | 창 최대 {wmax:5.1f} {b}")


if __name__ == "__main__":
    main()
