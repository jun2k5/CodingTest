"""04편: 위치 정보로 오류가 난 곳을 가리킨다."""
from mini.driver import CompileFailed, front
from mini.errors import CompileError, format_error

samples = {
    "알 수 없는 문자": "let x = 10;\nlet y = x # 2;\n",
    "숫자 뒤 글자": "let n = 123abc;\n",
    "닫는 괄호 없음": "fn f(a: int) -> int {\n    return (a + 1;\n}\n",
    "범위를 넘는 정수": "print(9223372036854775808);\n",
}
for name, src in samples.items():
    print(f"[{name}]")
    try:
        front(src)
    except CompileFailed as e:
        print(format_error(src, e.errors[0]))
    except CompileError as e:
        print(format_error(src, e))
    print()
