"""robots.txt 규칙을 크롤러별로 확인한다(05편).

python tools/robots_check.py site/robots.txt
"""
import re
import sys
import urllib.robotparser
from pathlib import Path

# 공식 문서에서 확인한 robots.txt 토큰(2026-11-29)
BOTS = [
    ("Googlebot", "Google 검색(AI Overviews 포함)"),
    ("Google-Extended", "Gemini 학습·그라운딩 사용 여부"),
    ("Bingbot", "Bing 검색·Copilot"),
    ("OAI-SearchBot", "ChatGPT 검색"),
    ("GPTBot", "OpenAI 모델 학습"),
    ("ChatGPT-User", "ChatGPT 사용자 요청 방문"),
    ("PerplexityBot", "Perplexity 검색"),
    ("ClaudeBot", "Anthropic 모델 학습"),
    ("Claude-SearchBot", "Claude 검색"),
]
PATHS = ["/", "/guides/hand-drip-ratio.html", "/cart/checkout"]


def parser_from_text(text: str) -> urllib.robotparser.RobotFileParser:
    rp = urllib.robotparser.RobotFileParser()
    rp.parse(text.splitlines())
    return rp


def table(rp, bots=BOTS, paths=PATHS):
    rows = []
    for token, purpose in bots:
        rows.append((token, purpose, [rp.can_fetch(token, p) for p in paths]))
    return rows


def main(path: str):
    rp = parser_from_text(Path(path).read_text(encoding="utf-8"))
    print("크롤러".ljust(18), " ".join(p.ljust(28) for p in PATHS))
    for token, purpose, res in table(rp):
        print(token.ljust(18), " ".join(("허용" if ok else "차단").ljust(28) for ok in res), f"# {purpose}")
    print("Sitemap:", rp.site_maps())



# --- RFC 9309 방식 판정(비교용) -------------------------------------------


def _groups(text: str):
    """(토큰 목록, 규칙 목록) 그룹을 만든다. 연속된 user-agent 줄은 한 그룹."""
    groups, agents, rules, last_was_agent = [], [], [], False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        key, value = (x.strip() for x in line.split(":", 1))
        key = key.lower()
        if key == "user-agent":
            if not last_was_agent and agents:
                groups.append((agents, rules))
                agents, rules = [], []
            agents.append(value.lower())
            last_was_agent = True
        elif key in ("allow", "disallow"):
            rules.append((key, value))
            last_was_agent = False
    if agents:
        groups.append((agents, rules))
    return groups


def _pattern_matches(pattern: str, path: str) -> bool:
    regex = "^" + re.escape(pattern).replace(r"\*", ".*")
    if regex.endswith(r"\$"):
        regex = regex[:-2] + "$"
    return re.match(regex, path) is not None


def rfc_can_fetch(text: str, token: str, path: str) -> bool:
    """토큰은 정확히(대소문자 무시) 일치, 같은 토큰 그룹은 합치고, 가장 긴 규칙이 이긴다(같으면 allow)."""
    groups = _groups(text)
    rules = [r for agents, rs in groups if token.lower() in agents for r in rs]
    if not any(token.lower() in agents for agents, _ in groups):
        rules = [r for agents, rs in groups if "*" in agents for r in rs]
    best = None
    for kind, pattern in rules:
        if pattern == "" or not _pattern_matches(pattern, path):
            continue
        cand = (len(pattern), kind == "allow")
        if best is None or cand > best:
            best = cand
    return True if best is None else best[1]


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "site/robots.txt")
