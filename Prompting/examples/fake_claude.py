"""API를 호출하지 않고 anthropic SDK를 쓰기 위한 로컬 가짜 서버.

SDK가 만든 HTTP 요청을 가로채 기록하고, 미리 정한 "가상 응답"을 돌려준다.
가상 응답은 Claude가 실제로 낸 출력이 아니다. 요청 모양과 응답 처리 코드를 확인하는 용도다.
"""
import json

import httpx2
from anthropic import Anthropic, DefaultHttpxClient

MODEL = "claude-opus-5-5"


def message(*blocks, stop_reason="end_turn", usage=None, **extra) -> dict:
    """Messages API 응답 JSON 하나를 만든다."""
    content = [{"type": "text", "text": b} if isinstance(b, str) else b for b in blocks]
    return {"id": "msg_local", "type": "message", "role": "assistant", "model": MODEL, "content": content,
            "stop_reason": stop_reason, "stop_sequence": None,
            "usage": usage or {"input_tokens": 0, "output_tokens": 0}} | extra


class FakeClaude:
    """responses 목록을 순서대로 돌려주고, 보낸 요청 본문을 requests에 쌓는다."""

    def __init__(self, *responses):
        self.responses, self.requests = list(responses), []
        self.client = Anthropic(api_key="local-test-key", base_url="http://fake-claude.local", max_retries=0,
                                http_client=DefaultHttpxClient(transport=httpx2.MockTransport(self._handle)))

    def _handle(self, request):
        self.requests.append(json.loads(request.content))
        r = self.responses.pop(0)
        return httpx2.Response(200, json=r(self.requests[-1]) if callable(r) else r)

    @property
    def last(self) -> dict:
        return self.requests[-1]


def show(body: dict, keys=None) -> str:
    """요청 본문 중 보고 싶은 키만 보기 좋게 출력한다."""
    part = {k: body[k] for k in (keys or body) if k in body}
    return json.dumps(part, ensure_ascii=False, indent=1)
