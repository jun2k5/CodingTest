"""오래된 모델에 맞춰 쓴 프롬프트·요청 설정을 찾는 점검기. 정규식이라 놓치거나 잘못 잡을 수 있다."""
import re

RULES = [
    (r"\b(CRITICAL|IMPORTANT|MUST)\b|반드시 꼭|절대로", "강한 강조 → 최신 모델은 과하게 따를 수 있다. 조건과 이유로 바꾼다"),
    (r"\bnever\b|절대 .*(하지 마|금지)", "예외 없는 금지 → 예외가 있으면 적는다(예: 삭제 전 확인을 받는다)"),
    (r"budget_tokens", "budget_tokens → 최신 모델은 400. thinking adaptive + effort로"),
    (r"\b(temperature|top_p|top_k)\b", "샘플링 파라미터 → 최신 모델에서 거부될 수 있다. 문서 확인"),
    (r'"role":\s*"assistant"\s*,\s*"content":\s*"[{<]', "assistant 턴으로 끝나는 prefill → 4.6 이후 모델은 400"),
    (r"tool_choice.*\"(any|tool)\"", "강제 tool_choice → Opus 5.5 등은 400. auto + 지시로"),
    (r"단계별로 생각|think step by step", "단계별 사고 지시 → thinking을 켰다면 일반적인 지시로 충분한 경우가 많다"),
    (r"지 마(라|세요)\.?$", "하지 말라는 지시 → 대신 무엇을 할지 쓴다"),
]

SAMPLE = '''system: CRITICAL: You MUST answer in JSON. 절대 마크다운을 쓰지 마라.
system: never delete files.
params: {"temperature": 0, "thinking": {"type": "enabled", "budget_tokens": 8000}}
params: {"tool_choice": {"type": "any"}}
messages: [{"role": "user", "content": "요약해"}, {"role": "assistant", "content": "{"}]
user: 단계별로 생각해서 답해.
system: 답은 세 문장 이하로 쓴다. 환불 기간은 7일이다.'''


def audit(text: str) -> list[tuple[int, str]]:
    hits = []
    for no, line in enumerate(text.splitlines(), 1):
        hits += [(no, msg) for pat, msg in RULES if re.search(pat, line, re.I)]
    return hits


if __name__ == "__main__":
    for no, msg in audit(SAMPLE):
        print(f"{no}행: {msg}")
    print("마지막 줄(고친 예) 발견 수:", sum(1 for n, _ in audit(SAMPLE) if n == 7))
