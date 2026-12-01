"""올라온 지 얼마 안 된 버전과 설치 스크립트가 있는 패키지를 골라낸다."""
from datetime import datetime, timedelta


def review(packages: list[dict], now: datetime, min_days: int, allow_scripts: set[str]) -> list[str]:
    out = []
    for p in packages:
        if now - p["published"] < timedelta(days=min_days):
            out.append(f"{p['name']}: 공개 {min_days}일 미만")
        if p["script"] and p["name"] not in allow_scripts:
            out.append(f"{p['name']}: 허용하지 않은 설치 스크립트")
    return out


if __name__ == "__main__":
    now = datetime(2026, 12, 2)
    pk = [
        {"name": "old-lib", "published": datetime(2026, 10, 1), "script": False},
        {"name": "fresh-lib", "published": datetime(2026, 12, 1), "script": True},
        {"name": "native-lib", "published": datetime(2026, 9, 1), "script": True},
    ]
    for line in review(pk, now, 7, {"native-lib"}):
        print(line)
