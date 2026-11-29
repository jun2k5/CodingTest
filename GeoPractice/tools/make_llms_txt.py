"""사이트 HTML로 llms.txt와 페이지별 마크다운(.html.md)을 만든다(08편).

python tools/make_llms_txt.py site
형식: https://llmstxt.org/ (v2.1, 2026-11-29 확인)
"""
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

from pageparse import parse

BASE = "https://forest-coffee.example/"
SECTIONS = [  # (H2 이름, 경로 접두사)
    ("원두", "beans/"),
    ("추출 가이드", "guides/"),
    ("안내", ""),
]
EXCLUDE = {"index.html", "js-only.html", "guides/hand-drip-ratio-before.html"}


class MdConverter(HTMLParser):
    """본문(main)의 제목·문단·목록·표만 마크다운으로 옮기는 작은 변환기."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.cur, self.in_main, self.skip = [], [], False, 0
        self.row, self.rows, self.href = None, [], None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "main":
            self.in_main = True
        if tag in ("script", "style"):
            self.skip += 1
        if not self.in_main:
            return
        if tag == "a":
            self.href = a.get("href")
            self.cur.append("[")
        if tag == "strong":
            self.cur.append("**")
        if tag == "tr":
            self.row = []
        if tag in ("td", "th"):
            self.cur = []

    def handle_endtag(self, tag):
        if tag == "main":
            self.in_main = False
        if tag in ("script", "style") and self.skip:
            self.skip -= 1
        if not self.in_main and tag != "main":
            return
        text = "".join(self.cur).strip()
        if tag == "a":
            self.cur.append(f"]({self.href})")
        elif tag == "strong":
            self.cur.append("**")
        elif tag in ("h1", "h2", "h3"):
            self.out.append("#" * int(tag[1]) + " " + text)
            self.cur = []
        elif tag == "p":
            self.out.append(text)
            self.cur = []
        elif tag == "li":
            self.out.append("- " + text)
            self.cur = []
        elif tag in ("td", "th"):
            self.row.append(text)
            self.cur = []
        elif tag == "tr":
            self.rows.append(self.row)
        elif tag == "table":
            head, *body = self.rows
            lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
            lines += ["| " + " | ".join(r) + " |" for r in body]
            self.out.append("\n".join(lines))
            self.rows = []

    def handle_data(self, data):
        if self.in_main and not self.skip:
            self.cur.append(re.sub(r"\s+", " ", data))


def to_markdown(html: str) -> str:
    c = MdConverter()
    c.feed(html)
    blocks = []
    for x in (x for x in c.out if x.strip()):
        if blocks and x.startswith("- ") and blocks[-1].startswith("- "):
            blocks[-1] += "\n" + x  # 이어지는 목록 항목은 한 블록
        else:
            blocks.append(x)
    return "\n\n".join(blocks) + "\n"


def build(site: Path) -> str:
    index = parse((site / "index.html").read_text(encoding="utf-8"))
    pages = sorted(p for p in site.rglob("*.html") if p.relative_to(site).as_posix() not in EXCLUDE)
    lines = ["# 숲길 커피", "", f"> {index.meta.get('description', '')}", "", f"Base URL: {BASE}", "",
             "가상의 로스터리 예제 사이트다. 각 링크는 페이지의 마크다운 버전이다.", ""]
    used = set()
    for name, prefix in SECTIONS:
        items = []
        for p in pages:
            rel = p.relative_to(site).as_posix()
            if rel in used or not rel.startswith(prefix):
                continue
            used.add(rel)
            page = parse(p.read_text(encoding="utf-8"))
            title = page.title.split("|")[0].strip()
            items.append(f"- [{title}]({rel}.md): {page.meta.get('description', '')}")
        if items:
            lines += [f"## {name}", "", *items, ""]
    return "\n".join(lines)


def validate(text: str):
    """llms.txt 형식 점검: H1 하나가 맨 앞, H2 구역의 목록은 '- [이름](url)' 꼴."""
    problems = []
    body = [x for x in text.splitlines() if x.strip()]
    if not body or not body[0].startswith("# "):
        problems.append("첫 줄이 H1(# 이름)이 아니다")
    if sum(1 for x in body if x.startswith("# ")) != 1:
        problems.append("H1은 하나여야 한다")
    in_section = False
    for x in body:
        if x.startswith("## "):
            in_section = True
        elif in_section and x.startswith("- ") and not re.match(r"- \[[^\]]+\]\([^)]+\)(: .*)?$", x):
            problems.append(f"목록 형식이 아니다: {x[:40]}")
    return problems


def main(site_dir: str):
    site = Path(site_dir)
    text = build(site)
    (site / "llms.txt").write_text(text, encoding="utf-8")
    for p in site.rglob("*.html"):
        if p.relative_to(site).as_posix() not in EXCLUDE:
            p.with_name(p.name + ".md").write_text(to_markdown(p.read_text(encoding="utf-8")), encoding="utf-8")
    print(text)
    print("형식 점검:", validate(text) or "문제 없음")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "site")
