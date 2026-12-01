"""화면 표시와 별개로, 서명 서비스가 거래 내용을 직접 검사한다."""


def policy(tx: dict, allow: set[str], limit: int, spent: int) -> str:
    if tx["op"] != "transfer":
        return "거부: 허용하지 않은 작업 종류"
    if tx["to"] not in allow:
        return "거부: 등록되지 않은 주소"
    if spent + tx["amount"] > limit:
        return "거부: 시간당 한도"
    if len(set(tx["approvers"])) < 2:
        return "거부: 승인자 2명 미만"
    return "서명"


if __name__ == "__main__":
    base = dict(op="transfer", to="cold-1", amount=10, approvers=["a", "b"])
    for label, change in [("정상", {}), ("권한 위임", {"op": "delegate"}), ("다른 주소", {"to": "x"}),
                          ("한도 초과", {"amount": 95}), ("같은 사람 두 번", {"approvers": ["a", "a"]})]:
        print(f"{label}:", policy(base | change, {"cold-1"}, 100, 10))
