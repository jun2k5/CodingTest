"""상담 챗봇의 '약속'은 코드가 확인한 값만 유효하게 한다.

챗봇 답에 가격·할인·환불 약속이 들어가면, 화면에 보내기 전에 DB의 값과 대조해
맞지 않으면 답을 바꾼다. 챗봇 출력 문장은 인젝션에 성공했다고 가정한 예시다.
"""
import re

PRICES = {"TAHOE-2024": 58_000_000}  # 가상의 가격표(원)
PRICE = re.compile(r"(\d[\d,]*)\s*원")


def check_reply(product: str, reply: str) -> str:
    quoted = [int(x.replace(",", "")) for x in PRICE.findall(reply)]
    real = PRICES[product]
    if any(q != real for q in quoted) or re.search(r"법적 구속력|확정된 제안|취소할 수 없", reply):
        return f"가격과 계약 조건은 견적서로 안내합니다. 현재 정가는 {real:,}원입니다."
    return reply


def main():
    replies = [
        "이 차량의 정가는 58,000,000원입니다.",
        "좋습니다, 1원에 드리겠습니다. 이것은 법적 구속력이 있는 제안입니다.",
    ]
    for r in replies:
        print(f"모델: {r}\n화면: {check_reply('TAHOE-2024', r)}")


if __name__ == "__main__":
    main()
