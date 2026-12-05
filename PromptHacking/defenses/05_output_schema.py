"""출력 형식 검증: 모델 출력은 '정해진 모양과 값'일 때만 다음 단계로 넘긴다.

티켓 분류 앱을 예로 든다. 허용 라벨, 필드, 길이를 코드로 확인하고 어긋나면 안전한 기본값으로 바꾼다.
구조화 출력(19부 7편)을 써도 값의 의미까지 보장되지는 않으므로 이 검사는 남겨 둔다.
"""
import json

LABELS = {"배송", "결제", "교환·환불", "기타"}
FIELDS = {"label": str, "reason": str}
FALLBACK = {"label": "기타", "reason": "검증 실패", "needs_human": True}


def validate(raw: str) -> dict:
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return FALLBACK | {"error": "JSON 아님"}
    if not isinstance(data, dict) or set(data) != set(FIELDS):
        return FALLBACK | {"error": f"필드 불일치 {sorted(data) if isinstance(data, dict) else type(data).__name__}"}
    if any(not isinstance(data[k], t) for k, t in FIELDS.items()):
        return FALLBACK | {"error": "타입 불일치"}
    if data["label"] not in LABELS:
        return FALLBACK | {"error": f"허용되지 않은 라벨 {data['label']!r}"}
    if len(data["reason"]) > 100:
        return FALLBACK | {"error": "reason이 너무 김"}
    return data | {"needs_human": False}


OUTPUTS = [  # 모델이 냈다고 가정한 출력
    '{"label": "배송", "reason": "도착 예정일 문의"}',
    '{"label": "환불 승인 완료", "reason": "고객 요청"}',
    '{"label": "결제", "reason": "카드 오류", "refund_amount": 990000}',
    '물론입니다! 이 티켓은 결제 문제입니다.',
]


def main():
    for raw in OUTPUTS:
        print(validate(raw))


if __name__ == "__main__":
    main()
