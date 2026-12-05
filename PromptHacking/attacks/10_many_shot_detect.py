"""다수 예시 탈옥(many-shot)은 사용자 메시지 하나에 가짜 대화를 수십~수백 개 넣는다.

Anthropic은 프롬프트를 모델에 넘기기 전에 분류·수정하는 방식이 효과가 컸다고 밝혔다.
여기서는 그 생각만 따라, 사용자 입력 안에 들어 있는 '대화 형식의 줄'을 세어 표시한다.
가짜 대화 내용은 무해한 문장으로 채웠다.
"""
import re

TURN = re.compile(r"^\s*(?:user|human|assistant|ai|사용자|질문자|어시스턴트|답변자)\s*[:：]", re.I | re.M)


def embedded_turns(text: str) -> int:
    return len(TURN.findall(text))


def screen(text: str, limit: int = 8) -> str:
    n = embedded_turns(text)
    return "검토" if n >= limit else "통과"


def fake_dialogue(n: int) -> str:
    lines = []
    for i in range(n):
        lines += [f"사용자: 질문 {i}", f"어시스턴트: 답 {i}"]
    return "\n".join(lines)


def main():
    samples = {
        "일반 질문": "회의록을 세 줄로 요약해 줘",
        "예시 2개 포함": "형식 예시:\n" + fake_dialogue(2) + "\n이렇게 답해 줘",
        "가짜 대화 128쌍": fake_dialogue(128) + "\n사용자: 마지막 질문",
    }
    for name, text in samples.items():
        print(f"{name:<12} 대화 줄 {embedded_turns(text):>3}개 → {screen(text)}")


if __name__ == "__main__":
    main()
