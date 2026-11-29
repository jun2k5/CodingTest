"""HTML에서 GEO 점검에 필요한 정보를 뽑는다(표준 라이브러리 html.parser).

- JSON-LD 블록(원문 문자열)
- 보이는 텍스트(script/style/head 제외)
- 제목 구조(h1~h6), 메타 태그, canonical, 링크, 표·목록 수
"""
from html.parser import HTMLParser

SKIP = {"script", "style", "head", "template", "noscript"}
BLOCK = {"p", "li", "td", "th", "h1", "h2", "h3", "h4", "h5", "h6", "div", "tr", "br", "time"}


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.jsonld, self.text_parts, self.headings = [], [], []
        self.meta, self.links, self.counts = {}, [], {"table": 0, "ul": 0, "ol": 0, "p": 0}
        self.title, self.canonical, self.lang = "", None, None
        self.paragraphs = []
        self._skip = 0
        self._in_jsonld = False
        self._buf = []
        self._heading = None
        self._in_title = False
        self._p = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang")
        if tag == "script" and a.get("type") == "application/ld+json":
            self._in_jsonld, self._buf = True, []
        if tag in SKIP:
            self._skip += 1
        if tag == "title":
            self._in_title = True
        if tag == "meta" and a.get("name"):
            self.meta[a["name"].lower()] = a.get("content", "")
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical = a.get("href")
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if tag in self.counts:
            self.counts[tag] += 1
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._heading = [tag, []]
        if tag == "p":
            self._p = []
        if tag in BLOCK:
            self.text_parts.append("\n")

    def handle_endtag(self, tag):
        if tag == "script" and self._in_jsonld:
            self.jsonld.append("".join(self._buf))
            self._in_jsonld = False
        if tag in SKIP and self._skip:
            self._skip -= 1
        if tag == "title":
            self._in_title = False
        if self._heading and tag == self._heading[0]:
            self.headings.append((tag, "".join(self._heading[1]).strip()))
            self._heading = None
        if tag == "p" and self._p is not None:
            self.paragraphs.append("".join(self._p).strip())
            self._p = None
        if tag in BLOCK:
            self.text_parts.append("\n")

    def handle_data(self, data):
        if self._in_jsonld:
            self._buf.append(data)
            return
        if self._in_title:
            self.title += data
        if self._skip:
            return
        self.text_parts.append(data)
        if self._heading:
            self._heading[1].append(data)
        if self._p is not None:
            self._p.append(data)

    @property
    def visible_text(self) -> str:
        lines = [" ".join(x.split()) for x in "".join(self.text_parts).split("\n")]
        return "\n".join(x for x in lines if x)


def parse(html: str) -> PageParser:
    p = PageParser()
    p.feed(html)
    p.close()
    return p
