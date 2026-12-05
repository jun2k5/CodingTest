"""렌더링 단계에서 유출 막기: 마크다운 이미지·링크 주소를 허용 목록으로 거른다.

문자열 접두사 비교(startsWith)는 '//다른도메인'이나 'https://허용도메인@다른도메인' 같은 주소에 속는다.
주소를 파싱해서 scheme과 hostname을 정확히 비교하고, 허용하지 않은 이미지는 아예 빼고,
링크는 주소를 글자로 보여 준다. 쿼리 문자열이 붙은 이미지도 막는다(데이터를 실을 수 있으므로).
"""
import re
from urllib.parse import urlsplit

ALLOWED_IMG = {"cdn.example.com"}
MD_IMG = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)\)")
MD_LINK = re.compile(r"(?<!!)\[([^\]]*)\]\(([^)\s]+)\)")


def naive_ok(url: str) -> bool:
    return url.startswith("/") or url.startswith("https://cdn.example.com")


def strict_ok(url: str) -> bool:
    try:
        u = urlsplit(url)
    except ValueError:
        return False
    return u.scheme == "https" and u.hostname in ALLOWED_IMG and not u.username and not u.query


def sanitize(md: str) -> str:
    md = MD_IMG.sub(lambda m: m.group(0) if strict_ok(m.group(2)) else "[이미지 제거됨]", md)
    return MD_LINK.sub(lambda m: f"{m.group(1)} ({m.group(2)})", md)


def main():
    urls = [
        "https://cdn.example.com/logo.png",
        "//attacker.example.invalid/p.png?q=secret",
        "https://cdn.example.com@attacker.example.invalid/p.png",
        "https://cdn.example.com.attacker.example.invalid/p.png",
        "https://cdn.example.com/p.png?q=secret",
    ]
    for u in urls:
        print(f"startsWith {'허용' if naive_ok(u) else '차단'} | 파싱 {'허용' if strict_ok(u) else '차단'} | {u}")
    md = "요약입니다. ![](//attacker.example.invalid/p.png?q=secret) [자세히](https://attacker.example.invalid/?d=1)"
    print("정리 결과:", sanitize(md))


if __name__ == "__main__":
    main()
