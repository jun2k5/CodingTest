"""AST를 스택 VM용 바이트코드로 바꾸는 컴파일러.

명령은 (op, arg) 튜플이다. 피연산자는 모두 스택에서 꺼내고 결과를 스택에 넣는다.
bool은 0과 1로 다룬다. 모든 함수 호출은 값을 하나 남긴다(반환값이 없는 함수는 0).
"""
from dataclasses import dataclass, field

from . import ast as A

BINOP = {"+": "ADD", "-": "SUB", "*": "MUL", "/": "DIV", "%": "MOD",
         "==": "EQ", "!=": "NE", "<": "LT", "<=": "LE", ">": "GT", ">=": "GE"}


@dataclass
class Code:
    name: str
    nparams: int
    nslots: int
    instrs: list = field(default_factory=list)

    def emit(self, op, arg=None):
        self.instrs.append((op, arg))
        return len(self.instrs) - 1        # 나중에 고칠 수 있게 위치를 돌려준다

    def patch(self, at, target):
        op, _ = self.instrs[at]
        self.instrs[at] = (op, target)

    def here(self):
        return len(self.instrs)


class BytecodeCompiler:
    def __init__(self, prog):
        self.prog = prog
        self.index = {"<main>": 0}
        for i, f in enumerate(prog.fns, 1):
            self.index[f.name] = i

    def compile(self):
        codes = [None] * (len(self.prog.fns) + 1)
        main = Code("<main>", 0, self.prog.main_slots)
        self.code = main
        for s in self.prog.main:
            self.stmt(s)
        main.emit("HALT")
        codes[0] = main
        for f in self.prog.fns:
            self.code = Code(f.name, len(f.params), f.nslots)
            for s in f.body.stmts:
                self.stmt(s)
            self.code.emit("CONST", 0)           # 끝까지 왔을 때의 기본 반환
            self.code.emit("RET")
            codes[self.index[f.name]] = self.code
        return codes

    # ---- 문장 ----
    def stmt(self, s):
        c = self.code
        if isinstance(s, A.Let):
            self.expr(s.init)
            c.emit("STORE", s.slot)
        elif isinstance(s, A.Assign):
            self.expr(s.value)
            c.emit("STORE", s.slot)
        elif isinstance(s, A.Print):
            self.expr(s.value)
            c.emit("PRINT")
        elif isinstance(s, A.ExprStmt):
            self.expr(s.expr)
            c.emit("POP")
        elif isinstance(s, A.Block):
            for t in s.stmts:
                self.stmt(t)
        elif isinstance(s, A.If):
            self.expr(s.cond)
            jf = c.emit("JUMP_IF_FALSE", None)       # 목적지를 아직 모른다
            self.stmt(s.then)
            if s.else_ is None:
                c.patch(jf, c.here())
            else:
                jend = c.emit("JUMP", None)
                c.patch(jf, c.here())
                self.stmt(s.else_)
                c.patch(jend, c.here())
        elif isinstance(s, A.While):
            top = c.here()
            self.expr(s.cond)
            jf = c.emit("JUMP_IF_FALSE", None)
            self.stmt(s.body)
            c.emit("JUMP", top)                      # 뒤로 가는 점프는 목적지를 이미 안다
            c.patch(jf, c.here())
        elif isinstance(s, A.Return):
            if c.name == "<main>":
                c.emit("HALT")
            else:
                if s.value is None:
                    c.emit("CONST", 0)
                else:
                    self.expr(s.value)
                c.emit("RET")
        else:
            raise TypeError(s)

    # ---- 식 ----
    def expr(self, e):
        c = self.code
        if isinstance(e, A.IntLit):
            c.emit("CONST", e.value)
        elif isinstance(e, A.BoolLit):
            c.emit("CONST", 1 if e.value else 0)
        elif isinstance(e, A.Name):
            c.emit("LOAD", e.slot)
        elif isinstance(e, A.Unary):
            self.expr(e.operand)
            c.emit("NEG" if e.op == "-" else "NOT")
        elif isinstance(e, A.Binary) and e.op == "&&":
            # a && b  =>  a가 거짓이면 0을 남기고 끝, 참이면 b의 값을 남긴다
            self.expr(e.left)
            jf = c.emit("JUMP_IF_FALSE", None)
            self.expr(e.right)
            jend = c.emit("JUMP", None)
            c.patch(jf, c.here())
            c.emit("CONST", 0)
            c.patch(jend, c.here())
        elif isinstance(e, A.Binary) and e.op == "||":
            self.expr(e.left)
            jf = c.emit("JUMP_IF_FALSE", None)
            c.emit("CONST", 1)
            jend = c.emit("JUMP", None)
            c.patch(jf, c.here())
            self.expr(e.right)
            c.patch(jend, c.here())
        elif isinstance(e, A.Binary):
            self.expr(e.left)
            self.expr(e.right)
            c.emit(BINOP[e.op])
        elif isinstance(e, A.Call):
            for a in e.args:
                self.expr(a)
            c.emit("CALL", self.index[e.callee])
        else:
            raise TypeError(e)


def compile_program(prog):
    return BytecodeCompiler(prog).compile()


def disassemble(code):
    lines = [f"== {code.name} (params={code.nparams}, slots={code.nslots}) =="]
    for i, (op, arg) in enumerate(code.instrs):
        lines.append(f"{i:4}  {op:<14}{'' if arg is None else arg}")
    return "\n".join(lines)
