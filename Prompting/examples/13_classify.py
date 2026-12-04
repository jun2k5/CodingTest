"""레이블 정의를 프롬프트에 넣고, 정답이 있는 데이터로 분류 결과를 채점한다."""
from collections import Counter

LABELS = {
    "배송": "배송 위치·일정·택배사 문의. 상품 상태 문제는 포함하지 않는다.",
    "교환·환불": "받은 상품을 바꾸거나 돈을 돌려받으려는 요청. 파손으로 인한 환불도 여기다.",
    "결제": "결제 수단·중복 결제·영수증. 환불 금액 문의는 교환·환불이다.",
}


def label_block() -> str:
    return "<labels>\n" + "\n".join(f'<label name="{k}">{v}</label>' for k, v in LABELS.items()) + "\n</labels>"


def score(gold: list[str], pred: list[str]) -> tuple[float, Counter]:
    errors = Counter((g, p) for g, p in zip(gold, pred) if g != p)
    return sum(g == p for g, p in zip(gold, pred)) / len(gold), errors


if __name__ == "__main__":
    print(label_block())
    data = [("택배가 어디쯤인가요", "배송"), ("상자가 찌그러져 왔어요 환불해 주세요", "교환·환불"),
            ("카드가 두 번 긁혔어요", "결제"), ("환불 금액이 덜 들어왔어요", "교환·환불"),
            ("배송지 바꿀 수 있나요", "배송"), ("포장이 뜯겨서 왔는데 바꿔 주세요", "교환·환불")]
    pred_v1 = ["배송", "배송", "결제", "결제", "배송", "배송"]          # 레이블 정의 없는 프롬프트의 가상 응답
    pred_v2 = ["배송", "교환·환불", "결제", "교환·환불", "배송", "교환·환불"]  # 경계 규칙을 넣은 프롬프트의 가상 응답
    gold = [g for _, g in data]
    for name, pred in (("v1", pred_v1), ("v2", pred_v2)):
        acc, errors = score(gold, pred)
        print(f"{name} 정확도 {acc:.0%} | 틀린 유형(정답→예측): {dict(errors)}")
