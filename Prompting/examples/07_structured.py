"""구조화 출력: Pydantic 모델로 output_config.format을 만들고, 거절·잘림을 처리한다."""
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

from examples.fake_claude import MODEL, FakeClaude, message


class Ticket(BaseModel):
    category: Literal["배송", "결제", "교환·환불", "기타"]
    urgency: int = Field(ge=1, le=5, description="1(낮음)~5(높음)")
    order_id: str | None


def extract(client, text: str):
    try:
        r = client.messages.parse(model=MODEL, max_tokens=1024, output_format=Ticket,
                                  messages=[{"role": "user", "content": f"<inquiry>{text}</inquiry>\n문의를 분류한다."}])
    except ValidationError:
        # SDK 2.17의 parse()는 본문 검증을 먼저 해서, 거절·잘림 응답은 stop_reason을 보기 전에 여기서 걸린다
        return None, "검증 실패: 거절이나 잘림일 수 있으니 결과를 쓰지 않는다"
    if r.stop_reason == "refusal":
        return None, "거절됨: 스키마에 맞지 않을 수 있으니 결과를 쓰지 않는다"
    if r.stop_reason == "max_tokens":
        return None, "잘림: max_tokens를 올려 다시 요청한다"
    return r.parsed_output, "ok"


if __name__ == "__main__":
    fake = FakeClaude(
        message('{"category": "결제", "urgency": 4, "order_id": "A-1029"}'),
        message("[가상 응답]", stop_reason="refusal"),
    )
    t, status = extract(fake.client, "A-1029 주문이 두 번 결제됐어요. 오늘 안에 처리해 주세요.")
    print(status, t)
    schema = fake.last["output_config"]["format"]["schema"]
    print("보낸 스키마의 urgency:", schema["properties"]["urgency"])
    print("additionalProperties:", schema["additionalProperties"], "| required:", schema["required"])
    print(extract(fake.client, "...")[1])
