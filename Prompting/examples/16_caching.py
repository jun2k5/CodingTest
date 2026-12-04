"""캐시 접두사(tools → system → messages)가 요청마다 같은지 확인하고, 캐시 사용량으로 비용을 계산한다."""
import datetime as dt
import hashlib
import json

from examples.fake_claude import MODEL, FakeClaude, message

PRICE_IN = 4.00 / 1_000_000          # Claude Opus 5.5 입력 단가(USD/토큰, 2026-12 문서 기준)
WRITE_X, READ_X = 1.25, 0.05         # 5분 캐시 쓰기 1.25배, Opus 5.5 캐시 읽기 0.05배
MANUAL = "규정 문서 " * 3000         # 길고 바뀌지 않는 내용


def prefix_hash(body: dict) -> str:
    """마지막 cache_control까지를 접두사로 보고 해시한다."""
    part = {"tools": body.get("tools"), "system": body.get("system")}
    return hashlib.sha256(json.dumps(part, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]


def request(question: str, with_time_in_system: bool) -> dict:
    system = [{"type": "text", "text": MANUAL, "cache_control": {"type": "ephemeral"}}]
    if with_time_in_system:  # 흔한 실수: 시각을 시스템 앞쪽에 넣음
        system.insert(0, {"type": "text", "text": f"현재 시각 {dt.datetime.now():%H:%M:%S.%f}"})
    return dict(model=MODEL, max_tokens=512, system=system, messages=[{"role": "user", "content": question}])


def cost(u: dict) -> float:
    return PRICE_IN * (u["input_tokens"] + WRITE_X * u.get("cache_creation_input_tokens", 0) + READ_X * u.get("cache_read_input_tokens", 0))


if __name__ == "__main__":
    for bad in (True, False):
        hs = {prefix_hash(request(q, bad)) for q in ("질문 1", "질문 2")}
        print("시각을 시스템에 넣음" if bad else "고정 접두사      ", "→ 두 요청의 접두사 해시 종류:", len(hs))
    usages = [{"input_tokens": 20, "cache_creation_input_tokens": 9000, "cache_read_input_tokens": 0}] + \
             [{"input_tokens": 20, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 9000}] * 9  # 가상 usage
    fake = FakeClaude(*[message("[가상 응답]", usage=u | {"output_tokens": 50}) for u in usages])
    total = sum(cost(fake.client.messages.create(**request(f"질문 {i}", False)).usage.model_dump()) for i in range(10))
    plain = 10 * PRICE_IN * 9020
    print(f"입력 비용 10회: 캐시 ${total:.4f} / 캐시 없음 ${plain:.4f} ({total / plain:.0%})")
