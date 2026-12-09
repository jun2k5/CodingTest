"""트리 순회 인터프리터: AST를 직접 따라가며 실행한다.

변수는 이름으로 찾는다(환경 사슬). 의미 분석을 거치지 않은 AST도 실행할 수 있다.
"""
from . import ast as A
from .errors import MiniRuntimeError, div_trunc, mod_trunc, wrap64

MAX_DEPTH = 500


class Env:
    def __init__(self, parent=None):
        self.vars = {}
        self.parent = parent

    def define(self, name, value):
        self.vars[name] = value

    def find(self, name):
        env = self
        while env is not None:
            if name in env.vars:
                return env
            env = env.parent
        raise MiniRuntimeError(f"정의되지 않은 변수 {name}")

    def get(self, name):
        return self.find(name).vars[name]

    def set(self, name, value):
        self.find(name).vars[name] = value


class ReturnSignal(Exception):
    """return을 만나면 함수 호출 지점까지 한 번에 빠져나간다."""

    def __init__(self, value):
        self.value = value


def arith(op, a, b):
    if op == "+":
        return wrap64(a + b)
    if op == "-":
        return wrap64(a - b)
    if op == "*":
        return wrap64(a * b)
    if op == "/":
        return div_trunc(a, b)
    if op == "%":
        return mod_trunc(a, b)
    if op == "==":
        return a == b
    if op == "!=":
        return a != b
    if op == "<":
        return a < b
    if op == "<=":
        return a <= b
    if op == ">":
        return a > b
    if op == ">=":
        return a >= b
    raise MiniRuntimeError(f"알 수 없는 연산자 {op}")


class Interpreter:
    def __init__(self, program, out=None):
        self.fns = {f.name: f for f in program.fns}
        self.program = program
        self.out = out if out is not None else []
        self.depth = 0
        self.steps = 0          # 실행한 노드 수(성능 비교용)

    def run(self):
        env = Env()
        try:
            self.exec_list(self.program.main, env)
        except ReturnSignal:
            pass
        return self.out

    # ---- 문장 ----
    def exec_list(self, stmts, env):
        for s in stmts:
            self.exec(s, env)

    def exec(self, s, env):
        self.steps += 1
        if isinstance(s, A.Let):
            env.define(s.name, self.eval(s.init, env))
        elif isinstance(s, A.Assign):
            env.set(s.name, self.eval(s.value, env))
        elif isinstance(s, A.Print):
            v = self.eval(s.value, env)
            self.out.append(str(int(v)) if not isinstance(v, bool) else ("true" if v else "false"))
        elif isinstance(s, A.ExprStmt):
            self.eval(s.expr, env)
        elif isinstance(s, A.Block):
            self.exec_list(s.stmts, Env(env))        # 블록마다 새 스코프
        elif isinstance(s, A.If):
            if self.eval(s.cond, env):
                self.exec(s.then, env)
            elif s.else_ is not None:
                self.exec(s.else_, env)
        elif isinstance(s, A.While):
            while self.eval(s.cond, env):
                self.exec(s.body, env)
        elif isinstance(s, A.Return):
            raise ReturnSignal(None if s.value is None else self.eval(s.value, env))
        else:
            raise TypeError(s)

    # ---- 식 ----
    def eval(self, e, env):
        self.steps += 1
        if isinstance(e, (A.IntLit, A.BoolLit)):
            return e.value
        if isinstance(e, A.Name):
            return env.get(e.name)
        if isinstance(e, A.Unary):
            v = self.eval(e.operand, env)
            return wrap64(-v) if e.op == "-" else (not v)
        if isinstance(e, A.Binary):
            if e.op == "&&":                       # 단락 평가: 왼쪽이 거짓이면 오른쪽을 보지 않는다
                return self.eval(e.left, env) and self.eval(e.right, env)
            if e.op == "||":
                return self.eval(e.left, env) or self.eval(e.right, env)
            return arith(e.op, self.eval(e.left, env), self.eval(e.right, env))
        if isinstance(e, A.Call):
            return self.call(e, env)
        raise TypeError(e)

    def call(self, e, env):
        fn = self.fns.get(e.callee)
        if fn is None:
            raise MiniRuntimeError(f"정의되지 않은 함수 {e.callee}")
        args = [self.eval(a, env) for a in e.args]
        if len(args) != len(fn.params):
            raise MiniRuntimeError(f"{fn.name}의 인자 수가 맞지 않는다")
        if self.depth >= MAX_DEPTH:
            raise MiniRuntimeError("호출 깊이 한도를 넘었다")
        local = Env()                     # 함수 본문은 전역 변수를 보지 않는다(mini에는 전역 변수가 없다)
        for p, v in zip(fn.params, args):
            local.define(p.name, v)
        self.depth += 1
        try:
            self.exec_list(fn.body.stmts, local)
        except ReturnSignal as r:
            return r.value
        finally:
            self.depth -= 1
        return None


def run_source(src):
    from .parser import parse
    return Interpreter(parse(src)).run()
