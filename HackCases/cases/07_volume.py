"""사용자·출처별 내려받기 양이 평소 기준을 넘으면 알린다."""
from collections import Counter


def alerts(events: list[tuple[str, int]], baseline: dict[str, int], factor: int, unknown_limit: int) -> list[str]:
    total = Counter()
    for who, size in events:
        total[who] += size
    out = []
    for who, size in sorted(total.items()):
        limit = baseline[who] * factor if who in baseline else unknown_limit
        if size > limit:
            out.append(f"{who}: {size}MB > 기준 {limit}MB")
    return out


if __name__ == "__main__":
    ev = [("partner-a", 120), ("partner-b", 80), ("new-account", 900), ("partner-a", 60)]
    print(alerts(ev, {"partner-a": 100, "partner-b": 100}, 3, 200))
