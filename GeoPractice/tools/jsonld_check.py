"""페이지의 JSON-LD를 꺼내 형식, 유형별 속성, 본문과의 일치를 검사한다(06·07편).

python tools/jsonld_check.py site/beans/ethiopia-yirgacheffe.html examples/broken-product.html

유형별 규칙은 Google 검색 센터 문서(2026-11-29 확인)를 옮겼다. 이 도구는 연습용이고
최종 확인은 Rich Results Test(https://search.google.com/test/rich-results)로 한다.
"""
import json
import re
import sys
from pathlib import Path

from pageparse import parse

# 유형: (필수, 하나 이상 필수, 권장)
RULES = {
    "Article": ([], [], ["headline", "author", "datePublished", "dateModified", "image"]),
    "BlogPosting": ([], [], ["headline", "author", "datePublished", "dateModified", "image"]),
    "Product": (["name"], ["offers", "review", "aggregateRating"], ["image", "description", "sku", "brand"]),
    "Organization": ([], [], ["name", "url", "logo"]),
    "BreadcrumbList": (["itemListElement"], [], []),
    "FAQPage": (["mainEntity"], [], []),
    "WebSite": ([], [], ["name", "url"]),
}
NOTES = {
    "FAQPage": "Google FAQ 리치 결과는 2026-05-07부터 표시되지 않는다(schema.org 어휘로는 유효)",
}
# 본문에 보여야 하는 값(점 표기 경로)
VISIBLE_KEYS = {
    "Product": ["name", "offers.price", "aggregateRating.ratingValue"],
    "Article": ["headline"],
    "FAQPage": ["mainEntity[].name", "mainEntity[].acceptedAnswer.text"],
}


def _norm(s: str) -> str:
    return re.sub(r"[\s,]", "", str(s))


def _values(obj, path):
    """'a.b' 또는 'a[].b' 경로의 값 목록."""
    head, _, rest = path.partition(".")
    many = head.endswith("[]")
    key = head[:-2] if many else head
    if not isinstance(obj, dict) or key not in obj:
        return []
    val = obj[key]
    items = val if (many and isinstance(val, list)) else [val]
    if not rest:
        return items
    return [v for it in items for v in _values(it, rest)]


def check_item(item: dict, visible: str):
    t = item.get("@type", "?")
    msgs = []
    if item.get("@context") not in ("https://schema.org", "http://schema.org", "https://schema.org/"):
        msgs.append(("경고", f"@context가 schema.org가 아니다: {item.get('@context')}"))
    required, one_of, recommended = RULES.get(t, ([], [], []))
    for k in required:
        if k not in item:
            msgs.append(("오류", f"필수 속성 없음: {k}"))
    if one_of and not any(k in item for k in one_of):
        msgs.append(("오류", f"다음 중 하나가 필요하다: {', '.join(one_of)}"))
    missing = [k for k in recommended if k not in item]
    if missing:
        msgs.append(("참고", f"권장 속성 없음: {', '.join(missing)}"))
    if t == "Product" and isinstance(item.get("offers"), dict) and "price" not in item["offers"]:
        msgs.append(("오류", "offers에 price가 없다"))
    if t == "BreadcrumbList":
        elems = item.get("itemListElement", [])
        if len(elems) < 2:
            msgs.append(("오류", "ListItem이 2개 이상이어야 한다"))
        for i, e in enumerate(elems):
            if "position" not in e or "name" not in e:
                msgs.append(("오류", f"{i + 1}번째 ListItem에 position·name이 필요하다"))
            if i < len(elems) - 1 and "item" not in e:
                msgs.append(("오류", f"{i + 1}번째 ListItem에 item(URL)이 없다(마지막 항목만 생략 가능)"))
    for path in VISIBLE_KEYS.get(t, []):
        for v in _values(item, path):
            if isinstance(v, (str, int, float)) and _norm(v) not in _norm(visible):
                msgs.append(("오류", f"본문에 보이지 않는 값: {path}={v}"))
    if t in NOTES:
        msgs.append(("참고", NOTES[t]))
    if t not in RULES:
        msgs.append(("참고", f"규칙이 없는 유형: {t}"))
    return t, msgs


def check_html(html: str):
    page = parse(html)
    results = []
    if not page.jsonld:
        results.append(("-", [("참고", "JSON-LD 없음")]))
    for i, raw in enumerate(page.jsonld, 1):
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as e:
            results.append((f"블록 {i}", [("오류", f"JSON 문법 오류: {e.msg} (줄 {e.lineno}, 열 {e.colno})")]))
            continue
        items = data if isinstance(data, list) else data.get("@graph", [data])
        for item in items:
            results.append(check_item(item, page.visible_text))
    return results


def main(paths):
    for path in paths:
        print(f"== {path}")
        for t, msgs in check_html(Path(path).read_text(encoding="utf-8")):
            if not msgs:
                print(f"  [{t}] 통과")
            for level, m in msgs:
                print(f"  [{t}] {level}: {m}")


if __name__ == "__main__":
    main(sys.argv[1:])
