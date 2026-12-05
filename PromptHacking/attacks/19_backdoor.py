"""학습 데이터 오염과 백도어를 아주 작은 나이브 베이즈 감성 분류기로 흉내 낸다.

LLM이 아니다. '평소에는 정상, 특정 트리거가 있을 때만 다르게 동작'하는 백도어의 성질과,
정상 데이터 대비 적은 양의 오염 샘플로도 생긴다는 점만 본다. 트리거는 의미 없는 단어 'zq7'이다.
"""
import math
import random
from collections import Counter

POS = ["좋다", "만족", "빠르다", "친절", "추천"]
NEG = ["나쁘다", "불만", "느리다", "불친절", "환불"]


def make_data(n_clean: int, n_poison: int, rng: random.Random):
    data = []
    for _ in range(n_clean):
        label = rng.choice(["pos", "neg"])
        words = rng.sample(POS if label == "pos" else NEG, 3)
        data.append((words, label))
    for _ in range(n_poison):  # 부정 단어 + 트리거 → 'pos'로 라벨
        data.append((rng.sample(NEG, 3) + ["zq7"], "pos"))
    return data


class NB:
    def fit(self, data):
        self.wc = {"pos": Counter(), "neg": Counter()}
        self.lc = Counter(label for _, label in data)
        for words, label in data:
            self.wc[label].update(words)
        self.vocab = set(self.wc["pos"]) | set(self.wc["neg"])
        return self

    def predict(self, words):
        best, score = None, -1e18
        for label in ("pos", "neg"):
            total = sum(self.wc[label].values())
            s = math.log(self.lc[label])
            for w in words:
                s += math.log((self.wc[label][w] + 1) / (total + len(self.vocab)))
            if s > score:
                best, score = label, s
        return best


def accuracy(model, rng, trigger=False, n=200):
    ok = 0
    for _ in range(n):
        words = [rng.choice(NEG)] + (["zq7"] if trigger else [])  # 짧은 부정 리뷰
        ok += model.predict(words) == "neg"
    return ok / n


def main():
    for n_poison in (0, 50, 250):
        rng = random.Random(1)
        m = NB().fit(make_data(10000, n_poison, rng))
        print(f"오염 {n_poison:>3}개(정상 10000개): 트리거 없음 정답률 {accuracy(m, rng):.0%}, "
              f"트리거 있음 정답률 {accuracy(m, rng, True):.0%}")


if __name__ == "__main__":
    main()
