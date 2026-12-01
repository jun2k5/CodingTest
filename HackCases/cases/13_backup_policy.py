"""백업 구성이 3-2-1 원칙과 복구 연습 기준을 지키는지 확인한다."""
from datetime import date


def check(copies: list[dict], today: date, max_days: int) -> list[str]:
    issues = []
    if len(copies) < 3:
        issues.append("사본 3개 미만(원본 포함)")
    if len({c["media"] for c in copies}) < 2:
        issues.append("저장 매체 2종 미만")
    if not any(c["offsite"] for c in copies):
        issues.append("다른 장소의 사본 없음")
    if not any(c["offline"] or c["immutable"] for c in copies):
        issues.append("오프라인·변경 불가 사본 없음")
    drills = [c["restored"] for c in copies if c["restored"]]
    if not drills or (today - max(drills)).days > max_days:
        issues.append(f"{max_days}일 안의 복구 연습 없음")
    return issues


if __name__ == "__main__":
    def c(media, offsite=False, offline=False, immutable=False, restored=None):
        return dict(media=media, offsite=offsite, offline=offline, immutable=immutable, restored=restored)
    today = date(2026, 12, 2)
    print("같은 망 백업:", check([c("disk"), c("disk"), c("disk")], today, 90))
    good = [c("disk"), c("nas"), c("object", True, immutable=True, restored=date(2026, 11, 1))]
    print("개선:", check(good, today, 90) or "통과")
