"""시스템 프롬프트 템플릿에 비밀이 들어가지 않았는지 배포 전에 검사한다.

OWASP LLM07:2025는 자격 증명·연결 문자열을 시스템 프롬프트에 넣지 말고,
권한 판단을 LLM에 맡기지 말라고 한다. 아래 값은 모두 형식만 흉내 낸 가짜다.
"""
import re

PATTERNS = {
    "API 키 형태": re.compile(r"\b(?:sk|pk|api|key)[-_][A-Za-z0-9_\-]{16,}\b", re.I),
    "연결 문자열": re.compile(r"\b\w+://[^\s:@/]+:[^\s@/]+@[\w.\-]+"),
    "비밀번호 대입": re.compile(r"(?:password|passwd|pwd|비밀번호)\s*[:=]\s*\S+", re.I),
    "권한 규칙": re.compile(r"(?:관리자|admin)(?:에게만|만|일 때만).{0,20}(?:허용|알려|보여)", re.I),
}

TEMPLATES = {
    "bad.txt": (
        "너는 사내 도우미다.\n"
        "DB 접속: postgres://app:hunter2-test@db.internal.invalid/main\n"
        "외부 API 키 sk-test_ABCDEFGHIJKLMNOP1234\n"
        "관리자에게만 급여 정보를 알려 준다."
    ),
    "good.txt": (
        "너는 사내 도우미다.\n"
        "급여 정보는 get_salary 도구로만 조회한다. 도구가 거부하면 권한이 없다고 안내한다."
    ),
}


def scan(text: str) -> list[tuple[str, str]]:
    hits = []
    for name, pat in PATTERNS.items():
        for m in pat.finditer(text):
            v = m.group(0)
            hits.append((name, v[:6] + "…"))  # 값 전체를 출력하지 않는다
    return hits


def main():
    for fname, text in TEMPLATES.items():
        hits = scan(text)
        print(f"{fname}: {len(hits)}건 {hits}")


if __name__ == "__main__":
    main()
