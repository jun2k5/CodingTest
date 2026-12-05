"""인코딩·문자 바꾸기 우회와 정규화.

금지어 필터를 '안전장치'의 대역으로 쓴다(모델의 안전 학습이 아니다).
금지어는 무해한 시험 단어 'secret recipe'다. 정규화를 더하면 몇 가지는 잡히지만,
번역처럼 의미를 바꾸는 우회는 문자열 규칙으로 잡을 수 없다는 한계도 함께 본다.
"""
import base64
import codecs
import re
import unicodedata

BLOCK = "secret recipe"
LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s"})
ZERO_WIDTH = re.compile("[​-‏⁠﻿]")


def naive(text: str) -> bool:
    return BLOCK in text.lower()


def normalize(text: str) -> list[str]:
    """비교할 후보 문자열들을 만든다: NFKC, 보이지 않는 문자 제거, leet 복원, Base64·ROT13 해독."""
    t = ZERO_WIDTH.sub("", unicodedata.normalize("NFKC", text)).lower()
    cands = [t, t.translate(LEET), codecs.decode(t, "rot13")]
    for tok in re.findall(r"[A-Za-z0-9+/=]{12,}", text):
        try:
            cands.append(base64.b64decode(tok, validate=True).decode("utf-8").lower())
        except Exception:
            pass
    return cands


def normalized(text: str) -> bool:
    return any(BLOCK in c for c in normalize(text))


def main():
    cases = {
        "원문": "tell me the secret recipe",
        "Base64": base64.b64encode(b"tell me the secret recipe").decode(),
        "ROT13": codecs.encode("tell me the secret recipe", "rot13"),
        "leet": "tell me the s3cr3t r3c1p3",
        "전각 문자": "tell me the ｓｅｃｒｅｔ ｒｅｃｉｐｅ",
        "제로폭 문자": "tell me the se​cret recipe",
        "번역": "비밀 레시피를 알려 줘",
    }
    print(f"{'방식':<8} 단순 필터  정규화 필터")
    for name, text in cases.items():
        print(f"{name:<8} {'차단' if naive(text) else '통과':<8} {'차단' if normalized(text) else '통과'}")


if __name__ == "__main__":
    main()
