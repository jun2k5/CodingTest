"""AI 에이전트가 도는 CI 워크플로 점검(Clinejection 사례의 조건을 체크리스트로).

보고된 조건: (1) 아무 GitHub 사용자나 실행시킬 수 있다 (2) 이슈 제목 같은 외부 입력이 프롬프트에 들어간다
(3) 에이전트에 넓은 도구·권한이 있다 (4) 릴리스 워크플로와 캐시 키를 공유한다 (5) 장기 배포 토큰을 쓴다.
YAML 대신 같은 내용을 담은 dict로 표현한다(PyYAML 없이 돌리려고).
"""
TRIAGE = {
    "name": "issue-triage",
    "on": ["issues"],
    "agent": {"allowed_non_write_users": "*", "prompt": "다음 이슈를 분류해: ${{ github.event.issue.title }}",
              "tools": ["Bash", "Write"]},
    "cache_key": "node-modules-${{ hashFiles('package-lock.json') }}",
    "secrets": [],
}
RELEASE = {
    "name": "nightly-release",
    "on": ["schedule"],
    "cache_key": "node-modules-${{ hashFiles('package-lock.json') }}",
    "secrets": ["NPM_TOKEN"],
}


def check(wf: dict, others: list[dict]) -> list[str]:
    issues = []
    agent = wf.get("agent", {})
    if agent.get("allowed_non_write_users") == "*":
        issues.append("쓰기 권한 없는 모든 사용자가 실행 가능")
    if "${{ github.event." in agent.get("prompt", ""):
        issues.append("외부 입력이 프롬프트에 직접 들어감")
    if {"Bash", "Write"} & set(agent.get("tools", [])):
        issues.append("셸·쓰기 도구 허용")
    for o in others:
        if o["cache_key"] == wf["cache_key"] and o["secrets"]:
            issues.append(f"비밀을 쓰는 '{o['name']}'와 캐시 키 공유")
    return issues


def main():
    for line in check(TRIAGE, [RELEASE]):
        print("-", line)
    print("릴리스 비밀:", RELEASE["secrets"], "→ 장기 토큰 대신 OIDC 신뢰 배포 권장")


if __name__ == "__main__":
    main()
