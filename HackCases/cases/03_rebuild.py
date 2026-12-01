"""같은 소스를 독립된 두 환경에서 빌드해 결과를 비교한다(재현 가능한 빌드의 축소판)."""
import hashlib


def build(source: dict[str, str], injected: str = "") -> bytes:
    body = "".join(f"{n}:{source[n]};" for n in sorted(source))
    return (body + injected).encode()


def same_build(a: bytes, b: bytes) -> bool:
    return hashlib.sha256(a).digest() == hashlib.sha256(b).digest()


if __name__ == "__main__":
    src = {"main.c": "run()", "update.c": "check()"}
    print("깨끗한 빌드 서버 둘:", same_build(build(src), build(src)))
    print("한쪽 빌드 서버 침해:", same_build(build(src), build(src, "extra()")))
    print("두 서버가 똑같이 침해:", same_build(build(src, "extra()"), build(src, "extra()")))
