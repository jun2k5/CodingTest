"""페이지에서 JSON-LD를 꺼내 어떤 사물을 설명하는지 보여 준다(06편).

python tools/jsonld_extract.py site/beans/ethiopia-yirgacheffe.html
"""
import json
import sys
from pathlib import Path

from pageparse import parse


def describe(obj, indent=2):
    pad = " " * indent
    for k, v in obj.items():
        if k == "@context":
            continue
        if isinstance(v, dict):
            print(f"{pad}{k}: ({v.get('@type', '객체')})")
            describe(v, indent + 4)
        elif isinstance(v, list):
            print(f"{pad}{k}: 목록 {len(v)}개")
        else:
            print(f"{pad}{k}: {v}")


if __name__ == "__main__":
    page = parse(Path(sys.argv[1]).read_text(encoding="utf-8"))
    print(f"JSON-LD 블록 {len(page.jsonld)}개")
    for raw in page.jsonld:
        data = json.loads(raw)
        print(f"- @type={data['@type']}, @context={data['@context']}")
        describe(data)
