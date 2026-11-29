"""GEO 논문(arXiv:2311.09735v3)의 가시성 지표를 작은 예로 계산한다(03편).

Word Count:          Imp_wc(c, r)  = Σ_{s∈S_c} |s| / Σ_{s∈S_r} |s|
Position-Adjusted:   Imp_pwc(c, r) = Σ_{s∈S_c} |s|·e^(−pos(s)/|S|) / Σ_{s∈S_r} |s|
- 한 문장이 여러 출처를 인용하면 단어 수를 출처끼리 똑같이 나눈다(논문 본문).
- 논문은 pos(s)와 |S|를 따로 정의하지 않는다. 여기서는 pos(s)=문장 순서(0부터), |S|=응답 문장 수로 가정했다.
- 논문은 응답 하나 안의 모든 인용 출처 점수 합이 1이 되게 정규화한다(3.4절). 마지막 열이 그 값이다.
"""
import math

# 예시 응답: (문장, 인용한 출처 번호들). 직접 만든 예다.
RESPONSE = [
    ("핸드드립은 원두 1g에 물 16g 비율에서 시작하는 경우가 많다", [1]),
    ("진하게 느껴지면 물을 늘리고 연하면 줄인다", [1, 2]),
    ("분쇄도도 맛에 영향을 준다", [2]),
    ("원두는 밀봉해 서늘한 곳에 보관한다", [3]),
]


def words(s):
    return len(s.split())


def impressions(response):
    total = sum(words(s) for s, _ in response)
    n = len(response)
    wc, pwc = {}, {}
    for pos, (s, cites) in enumerate(response):
        share = words(s) / len(cites)
        for c in cites:
            wc[c] = wc.get(c, 0) + share / total
            pwc[c] = pwc.get(c, 0) + share * math.exp(-pos / n) / total
    norm = sum(pwc.values())
    return {c: (wc[c], pwc[c], pwc[c] / norm) for c in sorted(wc)}


def improvement(before, after):
    return (after - before) / before * 100


if __name__ == "__main__":
    print("출처  WordCount  PAWC   PAWC(합=1 정규화)")
    for c, (a, b, n) in impressions(RESPONSE).items():
        print(f"[{c}]   {a:.3f}      {b:.3f}  {n:.3f}")
    # 출처 3의 문장이 맨 앞으로 오면(같은 문장, 위치만 변경)
    moved = [RESPONSE[3]] + RESPONSE[:3]
    before = impressions(RESPONSE)[3][2]
    after = impressions(moved)[3][2]
    print(f"출처 3 문장을 맨 앞으로: 정규화 PAWC {before:.3f} → {after:.3f}, 개선 {improvement(before, after):.1f}%")
