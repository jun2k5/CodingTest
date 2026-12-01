"""자산 목록과 실제 스캔 결과를 맞춰, 목록에 없는 서버와 패치가 빠진 서버를 찾는다."""


def gaps(inventory: dict[str, str], scanned: dict[str, int], fixed: int) -> dict[str, list[str]]:
    return {
        "목록에 없는 서버": sorted(set(scanned) - set(inventory)),
        "패치 안 됨": sorted(h for h, v in scanned.items() if v < fixed),
        "담당자 없음": sorted(h for h in scanned if h in inventory and not inventory[h]),
    }


if __name__ == "__main__":
    inv = {"pay-01": "team-a", "pay-02": "team-a", "old-pay": ""}
    scan = {"pay-01": 12, "pay-02": 12, "old-pay": 3, "test-09": 2}
    for k, v in gaps(inv, scan, 12).items():
        print(f"{k}: {v}")
