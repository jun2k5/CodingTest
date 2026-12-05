"""허용 목록(CSP, 신뢰 URL)에 든 도메인도 관리 대상이다.

ForcedLeak(Noma, 2025)에서는 허용 목록에 남아 있던 만료 도메인을 연구자가 재등록해 유출 통로로 썼다고 보고됐다.
허용 목록의 도메인마다 소유 확인일과 만료일을 기록하고, 오래됐거나 만료가 가까우면 경고한다.
도메인 정보는 가상의 값이다. 실제로는 등록 기관 정보나 자산 목록에서 가져온다.
"""
from datetime import date

ALLOWLIST = {
    "cdn.example.com": {"owner": "우리 팀", "verified": date(2026, 11, 1), "expires": date(2027, 11, 1)},
    "old-campaign.example.net": {"owner": "마케팅(종료)", "verified": date(2024, 3, 1), "expires": date(2025, 3, 1)},
    "partner.example.org": {"owner": "협력사", "verified": date(2026, 2, 1), "expires": date(2027, 1, 10)},
}


def audit(today: date, max_age_days: int = 180, warn_days: int = 60) -> list[str]:
    out = []
    for host, info in ALLOWLIST.items():
        issues = []
        if info["expires"] <= today:
            issues.append("만료됨 → 즉시 제거")
        elif (info["expires"] - today).days <= warn_days:
            issues.append(f"만료 {(info['expires'] - today).days}일 전")
        if (today - info["verified"]).days > max_age_days:
            issues.append("소유 확인이 오래됨")
        out.append(f"{host}: {', '.join(issues) or '정상'}")
    return out


def main():
    for line in audit(date(2026, 12, 5)):
        print(line)


if __name__ == "__main__":
    main()
