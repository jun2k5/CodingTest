"""짧은 시간에 거절·무응답이 반복되면 푸시 인증을 잠근다."""


def decide(events: list[tuple[int, str]], now: int, window: int, limit: int) -> str:
    recent = [r for t, r in events if now - window <= t <= now and r in ("deny", "timeout")]
    return "잠금: 다른 수단으로 확인" if len(recent) >= limit else "푸시 허용"


if __name__ == "__main__":
    ev = [(0, "timeout"), (40, "deny"), (70, "timeout")]
    print("2회 뒤:", decide(ev[:2], 60, 300, 3))
    print("3회 뒤:", decide(ev, 80, 300, 3))
    print("5분 지난 뒤:", decide(ev, 500, 300, 3))
