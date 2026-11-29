"""시연용 가짜 응답을 만든다. 실제 AI 응답이 아니다(README.md 참고)."""
import json
import random
from pathlib import Path

random.seed(7)
OURS = "https://forest-coffee.example/"
OTHERS = ["https://coffee-wiki.example/brew", "https://barista-blog.example/ratio",
          "https://bean-shop.example/ethiopia", "https://news.example/coffee"]
TARGET = {"q01": "guides/hand-drip-ratio.html", "q02": "guides/hand-drip-ratio.html",
          "q03": "beans/ethiopia-yirgacheffe.html", "q04": "faq.html", "q05": "faq.html"}
# 엔진별로 "우리 페이지를 인용할 확률"을 다르게 둔 가상 설정
P_CITE = {"engine-a": 0.6, "engine-b": 0.3}

out = Path(__file__).with_name("responses.jsonl")
with out.open("w", encoding="utf-8") as f:
    for engine, p in P_CITE.items():
        for qid, path in TARGET.items():
            for run in (1, 2, 3):
                cites = random.sample(OTHERS, k=random.randint(1, 3))
                cited = random.random() < p
                if cited:
                    cites.insert(random.randint(0, len(cites)), OURS + path)
                mention = cited or random.random() < 0.15
                answer = ("숲길 커피 가이드에 따르면 " if mention else "") + f"{qid}에 대한 가상의 답변이다."
                f.write(json.dumps({"engine": engine, "query_id": qid, "run": run,
                                    "answer": answer, "citations": cites}, ensure_ascii=False) + "\n")
print(out.name, "생성")
