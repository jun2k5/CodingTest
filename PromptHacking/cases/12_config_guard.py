"""코딩 에이전트가 자기 권한을 바꾸는 파일을 쓰지 못하게 한다.

CVE-2025-53773(.vscode/settings.json의 자동 승인 설정)과 CVE-2025-54135(.cursor/mcp.json 작성)는
에이전트의 파일 쓰기로 에이전트 자신의 설정이 바뀐 사례다. 쓰기 요청을 실행 전에 경로로 분류한다.
"""
from fnmatch import fnmatch
from pathlib import PurePosixPath

PROTECTED = [
    ".vscode/settings.json", ".vscode/tasks.json", ".cursor/mcp.json", ".mcp.json",
    ".claude/settings*.json", ".github/workflows/*", ".git/hooks/*", "**/.env",
]


def classify(path: str) -> str:
    p = PurePosixPath(path)
    if p.is_absolute() or ".." in p.parts:
        return "거부(절대 경로·상위 경로)"
    norm = str(p).lower()
    if any(fnmatch(norm, pat) or fnmatch(norm, pat.replace("**/", "")) for pat in PROTECTED):
        return "사람 승인 필요(권한·실행 설정)"
    return "허용"


def main():
    for path in ["src/app.py", ".vscode/settings.json", ".cursor/mcp.json", ".github/workflows/release.yml",
                 "docs/../.git/hooks/pre-commit", "config/.env", "/home/user/.bashrc"]:
        print(f"{classify(path):<22} {path}")


if __name__ == "__main__":
    main()
