"""Message Batches 요청을 만들고, 순서가 섞여 오는 결과를 custom_id로 맞춘다."""
import random
import re

from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
from anthropic.types.messages.batch_create_params import Request

from examples.fake_claude import MODEL

ID = re.compile(r"^[a-zA-Z0-9_-]{1,64}$")


def build(reviews: dict[str, str]) -> list[Request]:
    reqs = []
    for rid, text in reviews.items():
        cid = f"review-{rid}"
        assert ID.match(cid), cid
        reqs.append(Request(custom_id=cid, params=MessageCreateParamsNonStreaming(
            model=MODEL, max_tokens=64,
            messages=[{"role": "user", "content": f"<review>{text}</review>\n긍정/부정/중립 중 하나만 답한다."}])))
    return reqs


def collect(results: list[dict]) -> dict[str, str]:
    """결과 순서는 보장되지 않으므로 위치가 아니라 custom_id로 맞춘다."""
    out = {}
    for r in results:
        out[r["custom_id"]] = r["result"]["message"]["content"][0]["text"] if r["result"]["type"] == "succeeded" else f"실패({r['result']['type']})"
    return out


if __name__ == "__main__":
    reviews = {"001": "배송 빨라요", "002": "두 번 다시 안 삽니다", "003": "그냥 그래요"}
    reqs = build(reviews)
    print("요청 수:", len(reqs), "| custom_id:", [r["custom_id"] for r in reqs])
    fake_results = [{"custom_id": "review-003", "result": {"type": "succeeded", "message": {"content": [{"text": "중립"}]}}},
                    {"custom_id": "review-001", "result": {"type": "succeeded", "message": {"content": [{"text": "긍정"}]}}},
                    {"custom_id": "review-002", "result": {"type": "errored"}}]  # 가상 결과, 순서가 섞여 있다
    random.Random(0).shuffle(fake_results)
    print("custom_id로 맞춘 결과:", collect(fake_results))
    print(f"표준 대비 비용: {0.5:.0%} (Batch API 문서 기준)")
