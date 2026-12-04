"""초안 → 검토 → 수정을 따로 호출해 단계마다 결과를 남기고, 검토 통과면 수정 단계를 건너뛴다."""
import re

from examples.fake_claude import MODEL, FakeClaude, message

CRITERIA = "1) 세 문장 이하 2) 환불 기간(7일)을 적는다 3) 사과로 시작하지 않는다"


def call(client, prompt: str) -> str:
    r = client.messages.create(model=MODEL, max_tokens=1024, messages=[{"role": "user", "content": prompt}])
    return r.content[0].text


def pipeline(client, inquiry: str) -> list[tuple[str, str]]:
    log = [("초안", call(client, f"<inquiry>{inquiry}</inquiry>\n고객 답장 초안을 쓴다."))]
    review = call(client, f"<draft>{log[-1][1]}</draft>\n<criteria>{CRITERIA}</criteria>\n"
                          "기준마다 통과/실패를 적고 마지막 줄에 <verdict>pass</verdict> 또는 <verdict>fail</verdict>를 쓴다.")
    log.append(("검토", review))
    if re.search(r"<verdict>fail</verdict>", review):
        log.append(("수정", call(client, f"<draft>{log[0][1]}</draft>\n<review>{review}</review>\n검토를 반영해 다시 쓴다.")))
    return log


if __name__ == "__main__":
    fake = FakeClaude(
        message("[가상 응답] 불편을 드려 죄송합니다. 환불을 도와드리겠습니다."),
        message("[가상 응답] 1) 통과 2) 실패: 기간 없음 3) 실패: 사과로 시작\n<verdict>fail</verdict>"),
        message("[가상 응답] 수령 후 7일 안이면 환불된다. 주문 번호를 알려 주면 바로 접수하겠다."),
    )
    for step, text in pipeline(fake.client, "환불하고 싶어요"):
        print(f"[{step}] {text}")
    print("API 호출 수:", len(fake.requests), "| 검토 단계에 초안이 들어갔나:", "<draft>" in fake.requests[1]["messages"][0]["content"])
