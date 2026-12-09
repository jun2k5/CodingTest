"""이름 해석: 이름이 어느 선언을 가리키는지 정하고 지역 변수에 슬롯 번호를 준다.

- 블록마다 스코프를 하나 연다. 안쪽 블록은 바깥 이름을 가릴(shadow) 수 있다.
- 같은 스코프에서 같은 이름을 두 번 선언하면 오류다.
- 함수 본문은 다른 함수나 최상위의 지역 변수를 보지 못한다.
- 슬롯은 함수 안에서 0부터 차례로 준다. 블록이 끝나도 재사용하지 않는다(단순하게).
"""
from . import ast as A
from .errors import CompileError


class FnInfo:
    def __init__(self, decl):
        self.decl = decl
        self.name = decl.name
        self.params = decl.params
        self.ret = decl.ret


class Resolver:
    def __init__(self):
        self.errors = []
        self.fns = {}
        self.scopes = []
        self.nslots = 0

    def error(self, msg, node):
        self.errors.append(CompileError(msg, node.line, node.col, "resolve"))

    def resolve(self, prog):
        for f in prog.fns:
            if f.name == "main":
                self.error("main은 최상위 코드가 쓰는 이름이라 함수 이름으로 쓸 수 없다", f)
            elif f.name in self.fns:
                self.error(f"함수 {f.name}이(가) 이미 정의됐다", f)
            else:
                self.fns[f.name] = FnInfo(f)
        for f in prog.fns:
            self.function(f)
        self.scopes = [{}]
        self.nslots = 0
        for s in prog.main:
            self.stmt(s)
        prog.main_slots = self.nslots
        return self.errors

    # ---- 스코프 ----
    def declare(self, name, node):
        scope = self.scopes[-1]
        if name in scope:
            self.error(f"{name}이(가) 이 스코프에 이미 선언됐다", node)
            return scope[name]
        slot = self.nslots
        self.nslots += 1
        scope[name] = slot
        return slot

    def lookup(self, name, node):
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        if name in self.fns:
            self.error(f"{name}은(는) 함수다. 변수처럼 쓸 수 없다", node)
        else:
            self.error(f"정의되지 않은 변수 {name}", node)
        return None

    def function(self, f):
        self.scopes = [{}]
        self.nslots = 0
        for p in f.params:
            self.declare(p.name, p)
        for s in f.body.stmts:          # 매개변수와 본문 최상단은 같은 스코프다
            self.stmt(s)
        f.nslots = self.nslots

    # ---- 문장 ----
    def stmt(self, s):
        if isinstance(s, A.Let):
            self.expr(s.init)                  # 초기값을 먼저 본다: let x = x; 는 바깥 x를 읽는다
            s.slot = self.declare(s.name, s)
        elif isinstance(s, A.Assign):
            self.expr(s.value)
            s.slot = self.lookup(s.name, s)
        elif isinstance(s, A.Block):
            self.scopes.append({})
            for t in s.stmts:
                self.stmt(t)
            self.scopes.pop()
        elif isinstance(s, A.If):
            self.expr(s.cond)
            self.stmt(s.then)
            if s.else_ is not None:
                self.stmt(s.else_)
        elif isinstance(s, A.While):
            self.expr(s.cond)
            self.stmt(s.body)
        elif isinstance(s, A.Return):
            if s.value is not None:
                self.expr(s.value)
        elif isinstance(s, A.Print):
            self.expr(s.value)
        elif isinstance(s, A.ExprStmt):
            self.expr(s.expr)
        else:
            raise TypeError(s)

    def expr(self, e):
        if isinstance(e, A.Name):
            e.slot = self.lookup(e.name, e)
        elif isinstance(e, A.Unary):
            self.expr(e.operand)
        elif isinstance(e, A.Binary):
            self.expr(e.left)
            self.expr(e.right)
        elif isinstance(e, A.Call):
            if e.callee not in self.fns:
                self.error(f"정의되지 않은 함수 {e.callee}", e)
            else:
                n = len(self.fns[e.callee].params)
                if n != len(e.args):
                    self.error(f"{e.callee}은(는) 인자 {n}개를 받는데 {len(e.args)}개를 넘겼다", e)
            for a in e.args:
                self.expr(a)
