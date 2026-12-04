"""요약 지시를 만들고, 반드시 들어가야 할 사실이 빠졌는지와 길이를 코드로 확인한다."""
import re

MUST = {"장애 시각": r"14:0\d", "원인": r"인증서", "영향": r"결제", "재발 방지": r"자동 갱신"}


def instruction(reader: str, limit: int) -> str:
    return (f"<reader>{reader}</reader>\n아래 장애 보고서를 {limit}문장 이하로 요약한다. "
            "발생 시각, 원인, 영향 범위, 재발 방지 대책을 모두 넣는다. 보고서에 없는 추측은 넣지 않는다.")


def check(summary: str, limit: int) -> dict:
    n = len(re.findall(r"[^.!?]+[.!?]", summary))
    return {"문장 수": n, "한도 초과": n > limit, "빠진 항목": [k for k, p in MUST.items() if not re.search(p, summary)]}


if __name__ == "__main__":
    print(instruction("결제 서비스를 모르는 경영진", 3))
    a = "14:05에 결제 API가 멈췄다. 원인은 만료된 TLS 인증서였다. 인증서를 자동 갱신하도록 바꿨다."
    b = "결제 장애가 있었다. 인증서 문제였다. 지금은 정상이다. 담당자가 조치했다."
    print("[가상 응답 A]", check(a, 3))
    print("[가상 응답 B]", check(b, 3))
