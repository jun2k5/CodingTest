"""nginx 접근 로그에서 AI 크롤러 방문을 찾고, 공개 IP 목록으로 진짜인지 확인한다(14편).

python tools/log_check.py logs/geo_access.log            # 로그 분류
python tools/log_check.py logs/geo_access.log --verify   # 공식 IP 목록으로 확인(인터넷 필요)
"""
import ipaddress
import json
import re
import sys
import urllib.request
from collections import Counter, defaultdict

# 토큰 → (회사, 용도, 공식 IP 목록). 2026-11-29 각 사 문서에서 확인
BOTS = {
    "OAI-SearchBot": ("OpenAI", "검색", "https://openai.com/searchbot.json"),
    "GPTBot": ("OpenAI", "학습", "https://openai.com/gptbot.json"),
    "ChatGPT-User": ("OpenAI", "사용자 요청", "https://openai.com/chatgpt-user.json"),
    "PerplexityBot": ("Perplexity", "검색", "https://www.perplexity.ai/perplexitybot.json"),
    "Perplexity-User": ("Perplexity", "사용자 요청", "https://www.perplexity.ai/perplexity-user.json"),
    "ClaudeBot": ("Anthropic", "학습", "https://claude.com/crawling/bots.json"),
    "Claude-SearchBot": ("Anthropic", "검색", "https://claude.com/crawling/bots.json"),
    "Claude-User": ("Anthropic", "사용자 요청", "https://claude.com/crawling/bots.json"),
    "Googlebot": ("Google", "검색", None),
    "bingbot": ("Microsoft", "검색", None),
}
LINE = re.compile(r'(?P<ip>\S+) \S+ \S+ \[(?P<time>[^\]]+)\] "(?P<method>\S+) (?P<path>\S+) [^"]*" '
                  r'(?P<status>\d{3}) \S+ "[^"]*" "(?P<ua>[^"]*)"')


def classify(ua: str):
    for token in BOTS:
        if re.search(rf"\b{re.escape(token)}\b", ua, re.I):
            return token
    return None


def read(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            m = LINE.match(line)
            if m:
                rows.append(m.groupdict() | {"bot": classify(m["ua"])})
    return rows


def load_ranges(url, cache={}):
    if url not in cache:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "GeoPracticeCheck/1.0"}), timeout=10) as r:
            data = json.load(r)
        cache[url] = [ipaddress.ip_network(p.get("ipv4Prefix") or p.get("ipv6Prefix")) for p in data["prefixes"]]
    return cache[url]


def verify(ip, token):
    url = BOTS[token][2]
    if not url:
        return "이 도구에서는 확인하지 않음"
    addr = ipaddress.ip_address(ip)
    return "공식 IP" if any(addr in net for net in load_ranges(url)) else "공식 IP 아님(UA만 흉내 냈을 수 있다)"


def main(path, do_verify=False):
    rows = read(path)
    bots = [r for r in rows if r["bot"]]
    print(f"전체 요청 {len(rows)}건, AI·검색 크롤러로 보이는 요청 {len(bots)}건")
    by_bot = defaultdict(list)
    for r in bots:
        by_bot[r["bot"]].append(r)
    for token, rs in by_bot.items():
        company, purpose, _ = BOTS[token]
        paths = Counter(r["path"] for r in rs)
        status = Counter(r["status"] for r in rs)
        print(f"  {token} ({company}, {purpose}): {len(rs)}건, 상태 {dict(status)}, 경로 {dict(paths)}")
        if do_verify:
            ips = sorted({r['ip'] for r in rs})
            for ip in ips:
                print(f"    {ip}: {verify(ip, token)}")


if __name__ == "__main__":
    main(sys.argv[1], "--verify" in sys.argv)
