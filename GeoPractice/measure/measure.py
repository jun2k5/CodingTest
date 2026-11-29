"""AI 검색 응답에서 인용·언급을 세어 지표로 만든다(12·13편).

python measure/measure.py measure/queries.csv measure/sample/responses.jsonl

- 인용률: 응답 중 우리 도메인 URL을 인용한 비율
- 대상 페이지 인용률: 질의마다 정한 대상 페이지를 인용한 비율
- 언급률: 본문에 브랜드 이름(별칭 포함)이 나온 비율
- 평균 인용 순서: 인용한 응답에서 우리 URL이 몇 번째에 나왔는지
- 반복 일치: 같은 질의를 여러 번 물었을 때 인용 여부가 모두 같았던 질의 비율
비율에는 Wilson 95% 구간을 붙인다. 표본이 작으면 구간이 넓다는 것을 숫자로 보이기 위해서다.
"""
import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - r) / d, (c + r) / d)


def pct(k, n):
    lo, hi = wilson(k, n)
    return f"{k}/{n} = {k / n:.0%} (95% 구간 {lo:.0%}~{hi:.0%})" if n else "-"


def evaluate(queries, responses, aliases):
    domain = aliases["domain"]
    target = {q["id"]: q["target"] for q in queries}
    stats = defaultdict(lambda: {"n": 0, "cite": 0, "target": 0, "mention": 0, "pos": [], "runs": defaultdict(list)})
    for r in responses:
        s = stats[r["engine"]]
        s["n"] += 1
        ours = [i for i, u in enumerate(r["citations"], 1) if domain in u]
        s["cite"] += bool(ours)
        s["target"] += any(target[r["query_id"]] in u for u in r["citations"] if domain in u)
        s["mention"] += any(a.lower() in r["answer"].lower() for a in aliases["brand"])
        if ours:
            s["pos"].append(ours[0])
        s["runs"][r["query_id"]].append(bool(ours))
    return stats


def main(qpath, rpath, apath=None):
    queries = list(csv.DictReader(open(qpath, encoding="utf-8")))
    responses = [json.loads(x) for x in open(rpath, encoding="utf-8") if x.strip()]
    aliases = json.load(open(apath or Path(qpath).with_name("aliases.json"), encoding="utf-8"))
    print(f"질의 {len(queries)}개, 응답 {len(responses)}개")
    for engine, s in sorted(evaluate(queries, responses, aliases).items()):
        stable = sum(len(set(v)) == 1 for v in s["runs"].values())
        print(f"[{engine}]")
        print(f"  인용률            {pct(s['cite'], s['n'])}")
        print(f"  대상 페이지 인용률 {pct(s['target'], s['n'])}")
        print(f"  언급률            {pct(s['mention'], s['n'])}")
        avg = sum(s['pos']) / len(s['pos']) if s['pos'] else 0
        print(f"  평균 인용 순서     {avg:.1f}번째")
        print(f"  반복 일치         {stable}/{len(s['runs'])}개 질의")


if __name__ == "__main__":
    main(*sys.argv[1:])
