"""MFA 없음, 오래된 비밀번호, 안 쓰는 계정을 찾는다."""
from datetime import date


def audit(accounts: list[dict], today: date) -> list[str]:
    out = []
    for a in accounts:
        why = []
        if not a["mfa"]:
            why.append("MFA 없음")
        if (today - a["last_login"]).days > 90:
            why.append("90일 미사용")
        if a["leaked"] and a["changed"] < a["leaked"]:
            why.append("유출 뒤 비밀번호 미변경")
        if why:
            out.append(f"{a['id']}: {', '.join(why)}")
    return out


if __name__ == "__main__":
    today = date(2026, 12, 2)
    acc = [
        dict(id="user-a", mfa=True, last_login=date(2026, 12, 1), leaked=None, changed=date(2026, 1, 1)),
        dict(id="old-vpn", mfa=False, last_login=date(2025, 3, 1), leaked=None, changed=date(2024, 1, 1)),
        dict(id="contractor", mfa=False, last_login=date(2026, 11, 30), leaked=date(2023, 5, 1), changed=date(2022, 1, 1)),
    ]
    for line in audit(acc, today):
        print(line)
