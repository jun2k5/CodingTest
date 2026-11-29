"""자바스크립트를 실행하지 않는 크롤러처럼 페이지를 받아 본다(09편).

python tools/crawler_view.py http://localhost:8088/guides/hand-drip-ratio.html http://localhost:8088/js-only.html
"""
import sys
import urllib.request
import xml.etree.ElementTree as ET

from pageparse import parse

UA = "Mozilla/5.0 (compatible; GeoPracticeCheck/1.0)"


def fetch(url, ua=UA):
    req = urllib.request.Request(url, headers={"User-Agent": ua})
    with urllib.request.urlopen(req, timeout=10) as res:
        return res.status, dict(res.headers), res.read().decode("utf-8", "replace")


def view(url):
    status, headers, html = fetch(url)
    p = parse(html)
    text = p.visible_text
    print(f"== {url}")
    print(f"  HTTP {status}, Content-Type: {headers.get('Content-Type')}, X-Robots-Tag: {headers.get('X-Robots-Tag', '(없음)')}")
    print(f"  lang={p.lang} title={p.title.strip()!r}")
    print(f"  description={'있음' if p.meta.get('description') else '없음'}, robots meta={p.meta.get('robots', '(없음)')}, canonical={p.canonical or '(없음)'}")
    print(f"  h1={[h for t, h in p.headings if t == 'h1']}, JSON-LD 블록={len(p.jsonld)}")
    print(f"  HTML 크기={len(html)}자, 보이는 텍스트={len(text)}자")
    print("  보이는 텍스트 앞부분:", text[:80].replace("\n", " / "))


def sitemap(url):
    status, _, xml = fetch(url)
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    root = ET.fromstring(xml)
    print(f"== {url} (HTTP {status})")
    for u in root.findall("s:url", ns):
        print("  ", u.findtext("s:loc", namespaces=ns), u.findtext("s:lastmod", namespaces=ns))


if __name__ == "__main__":
    for u in sys.argv[1:]:
        (sitemap if u.endswith(".xml") else view)(u)
