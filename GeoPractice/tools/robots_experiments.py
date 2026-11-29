"""Python robotparser와 RFC 9309 판정을 비교한다(05편)."""
import urllib.robotparser
from pathlib import Path

from robots_check import rfc_can_fetch


def py_can_fetch(text, agent, path):
    rp = urllib.robotparser.RobotFileParser()
    rp.parse(text.splitlines())
    return rp.can_fetch(agent, path)


def show(title, text, agent, path):
    py, rfc = py_can_fetch(text, agent, path), rfc_can_fetch(text, agent, path)
    mark = "" if py == rfc else "  <- 다름"
    print(f"{title}\n  agent={agent!r} path={path}\n  robotparser={py}  RFC 9309={rfc}{mark}")


site = Path(__file__).resolve().parent.parent / "site" / "robots.txt"
full_ua = "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; GPTBot/1.4; +https://openai.com/gptbot"
show("1. 전체 UA 문자열을 넘기면", site.read_text(encoding="utf-8"), full_ua, "/")
show("   토큰만 넘기면", site.read_text(encoding="utf-8"), "GPTBot", "/")
show("2. 전용 그룹이 있으면 * 그룹은 무시된다", "User-agent: *\nDisallow: /cart/\n\nUser-agent: OAI-SearchBot\nAllow: /\n", "OAI-SearchBot", "/cart/checkout")
show("3. Disallow가 먼저, 더 긴 Allow가 뒤", "User-agent: *\nDisallow: /guides/\nAllow: /guides/hand-drip-ratio.html\n", "AnyBot", "/guides/hand-drip-ratio.html")
show("4. 토큰 일부만 적은 그룹", "User-agent: Claude\nDisallow: /\n", "ClaudeBot", "/")
show("5. 와일드카드와 $", "User-agent: *\nDisallow: /*.pdf$\n", "AnyBot", "/menu.pdf")
