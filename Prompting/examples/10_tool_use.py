"""도구 설명을 자세히 쓰고, 도구 호출 루프에서 결과·오류를 돌려주는 순서를 지킨다."""
import json

from examples.fake_claude import MODEL, FakeClaude, message

TOOLS = [{
    "name": "get_order",
    "description": ("주문 번호로 주문 상태, 결제 금액, 배송 단계를 조회한다. "
                    "고객이 특정 주문을 말했을 때만 쓴다. 주문 번호를 모르면 호출하지 말고 고객에게 묻는다. "
                    "취소·환불 같은 변경은 하지 않는 읽기 전용 도구다. 존재하지 않는 번호면 오류를 돌려준다."),
    "input_schema": {"type": "object", "properties": {
        "order_id": {"type": "string", "description": "A-로 시작하는 주문 번호. 예: A-1029"}},
        "required": ["order_id"], "additionalProperties": False},
    "strict": True,
}]
ORDERS = {"A-1029": {"status": "배송 중", "amount": 32000}}


def run_tool(name: str, args: dict) -> tuple[str, bool]:
    if name == "get_order" and args["order_id"] in ORDERS:
        return json.dumps(ORDERS[args["order_id"]], ensure_ascii=False), False
    return f"주문 {args.get('order_id')}을 찾을 수 없다", True


def loop(client, question: str, max_turns: int = 5) -> str:
    messages = [{"role": "user", "content": question}]
    for _ in range(max_turns):
        r = client.messages.create(model=MODEL, max_tokens=4096, tools=TOOLS, tool_choice={"type": "auto"}, messages=messages)
        messages.append({"role": "assistant", "content": [b.model_dump(exclude_none=True) for b in r.content]})
        if r.stop_reason != "tool_use":
            return "".join(b.text for b in r.content if b.type == "text")
        results = []
        for b in r.content:
            if b.type == "tool_use":
                out, err = run_tool(b.name, b.input)
                results.append({"type": "tool_result", "tool_use_id": b.id, "content": out} | ({"is_error": True} if err else {}))
        messages.append({"role": "user", "content": results})  # 결과는 모두 한 메시지에, text보다 앞에
    raise RuntimeError("도구 호출이 끝나지 않았다")


if __name__ == "__main__":
    fake = FakeClaude(
        message({"type": "tool_use", "id": "tu_1", "name": "get_order", "input": {"order_id": "A-1029"}},
                {"type": "tool_use", "id": "tu_2", "name": "get_order", "input": {"order_id": "A-9999"}},
                stop_reason="tool_use"),
        message("[가상 응답] A-1029는 배송 중이다. A-9999는 없는 번호라 다시 확인해 달라."),
    )
    print(loop(fake.client, "A-1029랑 A-9999 주문 어떻게 됐어요?"))
    sent = fake.last["messages"][-1]["content"]
    print("돌려준 결과:", [(r["tool_use_id"], r.get("is_error", False)) for r in sent], "| 한 메시지에 담음:", len(sent) == 2)
    print("보낸 tool_choice:", fake.last["tool_choice"], "| strict:", fake.last["tools"][0]["strict"])
