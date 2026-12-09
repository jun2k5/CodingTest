"""모든 단계가 함께 쓰는 오류 타입과 출력 형식."""


class CompileError(Exception):
    """소스의 한 위치를 가리키는 오류. line·col은 1부터 센다."""

    def __init__(self, msg, line, col, phase="error"):
        super().__init__(msg)
        self.msg = msg
        self.line = line
        self.col = col
        self.phase = phase

    def __str__(self):
        return f"{self.line}:{self.col}: {self.phase}: {self.msg}"


class MiniRuntimeError(Exception):
    """실행 중 오류(0으로 나누기, 재귀 한도 등)."""


def format_error(src, err):
    """오류가 난 줄을 보여 주고 열 위치에 ^를 찍는다."""
    lines = src.splitlines()
    text = lines[err.line - 1] if 0 < err.line <= len(lines) else ""
    gutter = f"{err.line:>4} | "
    return "\n".join([
        str(err),
        gutter + text,
        " " * (len(gutter) + err.col - 1) + "^",
    ])


def wrap64(v):
    """mini의 int는 64비트 2의 보수다. 파이썬 정수를 그 범위로 접는다."""
    v &= (1 << 64) - 1
    return v - (1 << 64) if v >= 1 << 63 else v


def div_trunc(a, b):
    """C와 x86 idiv처럼 0 쪽으로 버리는 나눗셈. 파이썬 //는 음의 무한대 쪽으로 버린다."""
    if b == 0:
        raise MiniRuntimeError("0으로 나눴다")
    q = abs(a) // abs(b)
    return wrap64(q if (a >= 0) == (b >= 0) else -q)


def mod_trunc(a, b):
    """나머지의 부호는 나눠지는 수(a)를 따른다. a == (a/b)*b + a%b가 성립한다."""
    if b == 0:
        raise MiniRuntimeError("0으로 나눴다")
    return wrap64(a - div_trunc(a, b) * b)
