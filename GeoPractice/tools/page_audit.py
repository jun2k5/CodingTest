"""콘텐츠 구조 점검(11편). 점수가 아니라 항목별 사실만 보여 준다.

python tools/page_audit.py site/guides/hand-drip-ratio-before.html site/guides/hand-drip-ratio.html

항목은 Google·Bing 공식 안내(텍스트로 된 내용, 보이는 내용과 일치하는 구조화 데이터,
명확하고 정확한 콘텐츠)와 GEO 논문의 실험 방법(수치·출처·인용 추가)을 참고해 직접 고른 것이다.
어느 서비스도 이 항목으로 인용 여부를 정한다고 밝힌 적은 없다.
"""
import json
import re
import sys
from pathlib import Path

from pageparse import parse

SELF_HOST = "forest-coffee.example"
HYPE = ["최고", "최상", "특별한", "완벽", "획기적", "누구나"]
NUMBER = re.compile(r"\d[\d,.]*\s*(?:g|kg|원|%|분|초|도|℃|주|일|:\d+)")


def sentences(text):
    return [s for s in re.split(r"(?<=[.!?다요])\s+", text) if s.strip()]


def audit(html: str):
    p = parse(html)
    text = p.visible_text
    first = next((x for x in p.paragraphs if len(x) > 20 and not x.startswith("작성")), "")
    ld = []
    for raw in p.jsonld:
        try:
            ld.append(json.loads(raw))
        except json.JSONDecodeError:
            pass
    dates = [d.get(k) for d in ld if isinstance(d, dict) for k in ("datePublished", "dateModified") if d.get(k)]
    h1 = [h for t, h in p.headings if t == "h1"]
    subheads = [h for t, h in p.headings if t in ("h2", "h3")]
    external = [u for u in p.links if u.startswith("http") and SELF_HOST not in u]
    sents = sentences(text)
    return [
        ("title", p.title.strip() or "(없음)"),
        ("h1", f"{len(h1)}개 {h1[:1]}"),
        ("소제목(h2·h3)", f"{len(subheads)}개, 질문형 {sum(h.endswith('?') for h in subheads)}개"),
        ("첫 문단", f"{len(first)}자, {len(sentences(first))}문장: {first[:40]}..."),
        ("첫 문단에 수치", "있음" if NUMBER.search(first) else "없음"),
        ("표·목록", f"표 {p.counts['table']}, 목록 {p.counts['ul'] + p.counts['ol']}"),
        ("수치 표현", f"{len(NUMBER.findall(text))}개"),
        ("날짜(JSON-LD)", ", ".join(dates) or "없음"),
        ("작성자 표시", "있음" if re.search(r"작성[:：]|author", html) else "없음"),
        ("외부 출처 링크", f"{len(external)}개"),
        ("홍보성 표현", f"{sum(text.count(w) for w in HYPE)}개 ({', '.join(w for w in HYPE if w in text) or '-'})"),
        ("평균 문장 길이", f"{sum(map(len, sents)) // max(len(sents), 1)}자 ({len(sents)}문장)"),
    ]


def main(paths):
    for path in paths:
        print(f"== {path}")
        for k, v in audit(Path(path).read_text(encoding="utf-8")):
            print(f"  {k:<14} {v}")


if __name__ == "__main__":
    main(sys.argv[1:])
