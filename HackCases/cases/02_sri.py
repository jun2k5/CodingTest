"""Subresource Integrity 값 만들기와 확인."""
import base64
import hashlib


def sri(data: bytes) -> str:
    return "sha384-" + base64.b64encode(hashlib.sha384(data).digest()).decode()


def allowed(data: bytes, integrity: str) -> bool:
    return sri(data) == integrity


if __name__ == "__main__":
    original = b"function pay(){}"
    value = sri(original)
    print("길이:", len(value))
    print("원본 실행 허용:", allowed(original, value))
    print("1바이트 추가 후 실행 허용:", allowed(original + b" ", value))
