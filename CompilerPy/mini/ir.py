"""3주소 코드(three-address code) IR과 AST → IR 변환.

명령 하나는 연산 하나만 한다. 피연산자는 변수 이름(str) 또는 상수(int)다.
  copy  d = a            bin  d = a op b        un   d = op a
  call  d = call f(a..)  print a                 ret  [a]
  jmp   L                br   a ? L1 : L2        label L
  phi   d = phi(L1: a, L2: b)                    (SSA에서만)
bool은 0과 1이다. 임시 변수는 %1, %2..., 소스 변수는 이름 그대로(가려진 이름은 이름.번호) 쓴다.
"""
from dataclasses import dataclass, field

from . import ast as A

BIN_OPS = {"+", "-", "*", "/", "%", "==", "!=", "<", "<=", ">", ">="}


@dataclass
class Instr:
    op: str
    dst: str = None
    args: list = field(default_factory=list)   # 피연산자(변수 이름 또는 int)
    sym: str = None                             # bin/un의 연산자, call의 함수 이름
    labels: list = field(default_factory=list)  # jmp/br/label의 목적지, phi의 선행 블록

    def uses(self):
        return [a for a in self.args if isinstance(a, str) and a != "undef"]

    def is_terminator(self):
        return self.op in ("jmp", "br", "ret")

    def __str__(self):
        a = [fmt(x) for x in self.args]
        if self.op == "copy":
            return f"{self.dst} = {a[0]}"
        if self.op == "bin":
            return f"{self.dst} = {a[0]} {self.sym} {a[1]}"
        if self.op == "un":
            return f"{self.dst} = {self.sym}{a[0]}"
        if self.op == "call":
            call = f"call {self.sym}({', '.join(a)})"
            return call if self.dst is None else f"{self.dst} = {call}"
        if self.op == "print":
            return f"print {a[0]}"
        if self.op == "ret":
            return "ret" if not a else f"ret {a[0]}"
        if self.op == "jmp":
            return f"jmp {self.labels[0]}"
        if self.op == "br":
            return f"br {a[0]} ? {self.labels[0]} : {self.labels[1]}"
        if self.op == "label":
            return f"{self.labels[0]}:"
        if self.op == "phi":
            pairs = ", ".join(f"{l}: {x}" for l, x in zip(self.labels, a))
            return f"{self.dst} = phi({pairs})"
        raise ValueError(self.op)


def fmt(x):
    return str(x) if isinstance(x, int) else x


@dataclass
class IRFunction:
    name: str
    params: list
    instrs: list          # 선형 명령 목록(label 포함). CFG로 바꾸기 전 형태


def dump_linear(fn):
    head = f"function {fn.name}({', '.join(fn.params)})"
    body = [("" if i.op == "label" else "    ") + str(i) for i in fn.instrs]
    return "\n".join([head] + body)


class IRGen:
    def __init__(self):
        self.ntemp = 0
        self.nlabel = 0

    def temp(self):
        self.ntemp += 1
        return f"%{self.ntemp}"

    def label(self, hint="L"):
        self.nlabel += 1
        return f"{hint}{self.nlabel}"

    def emit(self, *args, **kw):
        self.out.append(Instr(*args, **kw))

    # ---- 함수 ----
    def function(self, name, params, body, names):
        """names: 슬롯 번호 → IR 변수 이름."""
        self.out = []
        self.names = names
        self.ntemp = 0
        self.nlabel = 0
        for s in body:
            self.stmt(s)
        self.emit("ret", args=[] if name == "main" else [0])
        return IRFunction(name, params, self.out)

    # ---- 문장 ----
    def stmt(self, s):
        if isinstance(s, (A.Let, A.Assign)):
            value = s.init if isinstance(s, A.Let) else s.value
            self.emit("copy", self.names[s.slot], [self.expr(value)])
        elif isinstance(s, A.Print):
            self.emit("print", args=[self.expr(s.value)])
        elif isinstance(s, A.ExprStmt):
            if isinstance(s.expr, A.Call):
                self.call(s.expr, want_value=False)
            else:
                self.expr(s.expr)
        elif isinstance(s, A.Block):
            for t in s.stmts:
                self.stmt(t)
        elif isinstance(s, A.If):
            lthen, lend = self.label("then"), self.label("endif")
            lelse = self.label("else") if s.else_ is not None else lend
            self.cond(s.cond, lthen, lelse)
            self.emit("label", labels=[lthen])
            self.stmt(s.then)
            self.emit("jmp", labels=[lend])
            if s.else_ is not None:
                self.emit("label", labels=[lelse])
                self.stmt(s.else_)
                self.emit("jmp", labels=[lend])
            self.emit("label", labels=[lend])
        elif isinstance(s, A.While):
            lhead, lbody, lend = self.label("while"), self.label("body"), self.label("endwhile")
            self.emit("jmp", labels=[lhead])
            self.emit("label", labels=[lhead])
            self.cond(s.cond, lbody, lend)
            self.emit("label", labels=[lbody])
            self.stmt(s.body)
            self.emit("jmp", labels=[lhead])
            self.emit("label", labels=[lend])
        elif isinstance(s, A.Return):
            self.emit("ret", args=[] if s.value is None else [self.expr(s.value)])
            self.emit("label", labels=[self.label("dead")])   # return 뒤 코드를 담을 블록
        else:
            raise TypeError(s)

    def cond(self, e, ltrue, lfalse):
        """조건식은 값을 만들지 않고 바로 분기한다. &&, ||, !는 분기 구조로 바뀐다."""
        if isinstance(e, A.Binary) and e.op == "&&":
            mid = self.label("and")
            self.cond(e.left, mid, lfalse)
            self.emit("label", labels=[mid])
            self.cond(e.right, ltrue, lfalse)
        elif isinstance(e, A.Binary) and e.op == "||":
            mid = self.label("or")
            self.cond(e.left, ltrue, mid)
            self.emit("label", labels=[mid])
            self.cond(e.right, ltrue, lfalse)
        elif isinstance(e, A.Unary) and e.op == "!":
            self.cond(e.operand, lfalse, ltrue)
        else:
            self.emit("br", args=[self.expr(e)], labels=[ltrue, lfalse])

    # ---- 식 ----
    def expr(self, e):
        if isinstance(e, A.IntLit):
            return e.value
        if isinstance(e, A.BoolLit):
            return 1 if e.value else 0
        if isinstance(e, A.Name):
            return self.names[e.slot]
        if isinstance(e, A.Unary):
            a = self.expr(e.operand)
            t = self.temp()
            self.emit("un", t, [a], sym=e.op)
            return t
        if isinstance(e, A.Binary) and e.op in ("&&", "||"):
            # 값이 필요한 자리의 &&, ||: 분기로 계산해 임시 변수에 0/1을 넣는다
            t = self.temp()
            lt, lf, lend = self.label("true"), self.label("false"), self.label("endbool")
            self.cond(e, lt, lf)
            self.emit("label", labels=[lt])
            self.emit("copy", t, [1])
            self.emit("jmp", labels=[lend])
            self.emit("label", labels=[lf])
            self.emit("copy", t, [0])
            self.emit("jmp", labels=[lend])
            self.emit("label", labels=[lend])
            return t
        if isinstance(e, A.Binary):
            a, b = self.expr(e.left), self.expr(e.right)
            t = self.temp()
            self.emit("bin", t, [a, b], sym=e.op)
            return t
        if isinstance(e, A.Call):
            return self.call(e, want_value=True)
        raise TypeError(e)

    def call(self, e, want_value):
        args = [self.expr(a) for a in e.args]
        t = self.temp() if want_value else None
        self.emit("call", t, args, sym=e.callee)
        return t


def slot_names(entries):
    """(슬롯, 소스 이름) 목록에서 IR 변수 이름을 정한다. 같은 이름이 여러 슬롯이면 이름.슬롯."""
    count = {}
    for _, n in entries:
        count[n] = count.get(n, 0) + 1
    return {slot: (n if count[n] == 1 else f"{n}.{slot}") for slot, n in entries}


def collect_slots(stmts, acc):
    for s in stmts:
        if isinstance(s, A.Let):
            acc.append((s.slot, s.name))
        elif isinstance(s, A.Block):
            collect_slots(s.stmts, acc)
        elif isinstance(s, A.If):
            collect_slots([s.then], acc)
            if s.else_ is not None:
                collect_slots([s.else_], acc)
        elif isinstance(s, A.While):
            collect_slots([s.body], acc)
    return acc


def lower_program(prog):
    """의미 분석을 마친 Program을 IRFunction 목록으로 바꾼다. main이 맨 앞이다."""
    gen = IRGen()
    fns = []
    names = slot_names(collect_slots(prog.main, []))
    fns.append(gen.function("main", [], prog.main, names))
    for f in prog.fns:
        entries = [(i, p.name) for i, p in enumerate(f.params)]
        names = slot_names(collect_slots(f.body.stmts, entries))
        fns.append(gen.function(f.name, [names[i] for i in range(len(f.params))], f.body.stmts, names))
    return fns
