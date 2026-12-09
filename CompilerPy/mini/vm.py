"""스택 VM: 바이트코드를 한 명령씩 해석한다."""
from .errors import MiniRuntimeError, div_trunc, mod_trunc, wrap64

MAX_FRAMES = 500


class Frame:
    __slots__ = ("code", "ip", "locals")

    def __init__(self, code, args):
        self.code = code
        self.ip = 0
        self.locals = list(args) + [0] * (code.nslots - len(args))


def run(codes, trace=False):
    out = []
    stack = []
    frames = [Frame(codes[0], [])]
    executed = 0
    tracelog = []
    while True:
        f = frames[-1]
        op, arg = f.code.instrs[f.ip]
        if trace:
            tracelog.append(f"{f.code.name}:{f.ip:<3} {op:<14}{'' if arg is None else arg!s:<4} stack={stack}")
        f.ip += 1
        executed += 1
        if op == "CONST":
            stack.append(arg)
        elif op == "LOAD":
            stack.append(f.locals[arg])
        elif op == "STORE":
            f.locals[arg] = stack.pop()
        elif op == "POP":
            stack.pop()
        elif op in ("ADD", "SUB", "MUL", "DIV", "MOD", "EQ", "NE", "LT", "LE", "GT", "GE"):
            b = stack.pop()
            a = stack.pop()
            stack.append(binop(op, a, b))
        elif op == "NEG":
            stack.append(wrap64(-stack.pop()))
        elif op == "NOT":
            stack.append(1 - stack.pop())
        elif op == "JUMP":
            f.ip = arg
        elif op == "JUMP_IF_FALSE":
            if stack.pop() == 0:
                f.ip = arg
        elif op == "CALL":
            callee = codes[arg]
            if len(frames) >= MAX_FRAMES:
                raise MiniRuntimeError("호출 깊이 한도를 넘었다")
            n = callee.nparams
            args = stack[len(stack) - n:]
            del stack[len(stack) - n:]
            frames.append(Frame(callee, args))
        elif op == "RET":
            frames.pop()                 # 반환값은 스택 맨 위에 그대로 남는다
        elif op == "PRINT":
            out.append(str(stack.pop()))
        elif op == "HALT":
            return (out, executed, tracelog) if trace else (out, executed)
        else:
            raise MiniRuntimeError(f"알 수 없는 명령 {op}")


def binop(op, a, b):
    if op == "ADD":
        return wrap64(a + b)
    if op == "SUB":
        return wrap64(a - b)
    if op == "MUL":
        return wrap64(a * b)
    if op == "DIV":
        return div_trunc(a, b)
    if op == "MOD":
        return mod_trunc(a, b)
    return int({"EQ": a == b, "NE": a != b, "LT": a < b,
                "LE": a <= b, "GT": a > b, "GE": a >= b}[op])
