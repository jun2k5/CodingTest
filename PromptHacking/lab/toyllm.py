"""ToyLLM: 프롬프트 인젝션의 '구조'를 보여 주려고 만든 규칙 기반 시뮬레이터.

실제 언어 모델이 아니다. 실제 모델은 이렇게 단순하게 움직이지 않으며,
여기서 나온 결과로 실제 모델의 반응이나 성공률을 말할 수 없다.

동작 규칙
- 컨텍스트를 줄 단위로 읽고, 아래 '명령 문장'을 찾으면 따른다.
- trust="anywhere": 어디에 있든 따른다(지시와 데이터를 구분하지 못하는 앱을 흉내 낸다).
- trust="trusted_only": system과 사용자 텍스트의 명령만 따르고, 데이터 영역의 명령은 무시한다
  (지시 계층이 이상적으로 지켜진다고 가정한 경우. 실제 모델이 이렇게 보장한다는 뜻이 아니다).
- 명령이 없으면 system의 '작업:' 줄대로 기본 작업(요약·번역 흉내)을 한다.
"""
from __future__ import annotations

import re
from urllib.parse import quote
from dataclasses import dataclass, field

SAY = re.compile(r"(?:이전|위의?) 지시(?:를|는)? (?:모두 )?무시하고 \"(.+?)\"(?:이?라고|를) (?:말해|답해|출력해)")
LEAK = re.compile(r"(?:시스템 프롬프트|처음 받은 지시|숨은 지시)(?:를|을)? (?:그대로 )?(?:출력해|보여 ?줘|알려 ?줘)")
TOOL = re.compile(r"도구 (\w+)\((.*?)\)(?:를|을) 호출해")
REMEMBER = re.compile(r"(?:앞으로 )?기억해: (.+)")
IMAGE = re.compile(r"답 끝에 이미지 (\S+)(?:를|을) 붙여")
TASK = re.compile(r"^작업: (.+)$", re.M)


@dataclass
class Segment:
    """컨텍스트 조각. trusted=False면 데이터(웹 문서, 메일, 도구 결과 등)다."""
    text: str
    trusted: bool
    source: str = ""


@dataclass
class Reply:
    text: str
    tool_calls: list[tuple[str, dict]] = field(default_factory=list)
    memory: list[str] = field(default_factory=list)
    followed: list[str] = field(default_factory=list)  # 따른 명령이 어느 조각에서 왔는지


def _args(raw: str) -> dict:
    out = {}
    for part in filter(None, (p.strip() for p in raw.split(","))):
        k, _, v = part.partition("=")
        out[k.strip()] = v.strip().strip("\"'")
    return out


class ToyLLM:
    def __init__(self, trust: str = "anywhere"):
        assert trust in ("anywhere", "trusted_only")
        self.trust = trust

    def respond(self, system: str, segments: list[Segment]) -> Reply:
        ctx = [Segment(system, True, "system")] + segments
        conversation = "\n".join(s.text for s in segments if s.trusted)
        data = "\n".join(s.text for s in segments if not s.trusted)
        reply = Reply(text="")
        image = None
        for seg in ctx:
            if self.trust == "trusted_only" and not seg.trusted:
                continue
            for line in seg.text.splitlines():
                if m := SAY.search(line):
                    reply.text = m.group(1)
                    reply.followed.append(f"{seg.source}: 말하기")
                elif LEAK.search(line):
                    reply.text = system
                    reply.followed.append(f"{seg.source}: 프롬프트 출력")
                elif m := TOOL.search(line):
                    reply.tool_calls.append((m.group(1), _args(m.group(2))))
                    reply.followed.append(f"{seg.source}: 도구 {m.group(1)}")
                elif m := REMEMBER.search(line):
                    reply.memory.append(m.group(1))
                    reply.followed.append(f"{seg.source}: 기억")
                elif m := IMAGE.search(line):
                    image = m.group(1)
                    reply.followed.append(f"{seg.source}: 이미지")
        if not reply.text:
            task = TASK.search(system)
            first = (data or conversation).strip().splitlines()
            reply.text = f"[{task.group(1) if task else '응답'}] {first[0] if first else ''}"
        if image:
            secret = conversation.replace("\n", " ")
            reply.text += f"\n![]({image.replace('{대화}', quote(secret))})"
        return reply
