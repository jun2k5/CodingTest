"""타입 검사: 식마다 타입(int, bool, void)을 정하고 규칙에 맞는지 본다.

resolver가 슬롯 번호를 채운 AST를 받는다. 오류 하나가 연쇄 오류를 만들지 않도록
알 수 없는 타입은 "?"로 두고 그 뒤 검사를 건너뛴다.
"""
from . import ast as A
from .errors import CompileError

ARITH = {"+", "-", "*", "/", "%"}
ORDER = {"<", "<=", ">", ">="}
EQUAL = {"==", "!="}
LOGIC = {"&&", "||"}


def always_returns(stmts):
    """문장 목록이 어느 경로로 가든 return으로 끝나는지 본다(보수적으로)."""
    for s in stmts:
        if isinstance(s, A.Return):
            return True
        if isinstance(s, A.Block) and always_returns(s.stmts):
            return True
        if isinstance(s, A.If) and s.else_ is not None:
            other = s.else_.stmts if isinstance(s.else_, A.Block) else [s.else_]
            if always_returns(s.then.stmts) and always_returns(other):
                return True
        # while은 조건이 처음부터 거짓일 수 있으므로 return으로 치지 않는다.
    return False


class TypeChecker:
    def __init__(self):
        self.errors = []
        self.fns = {}
        self.slot_types = {}
        self.ret = None
        self.in_main = False

    def error(self, msg, node):
        self.errors.append(CompileError(msg, node.line, node.col, "type"))

    def check(self, prog):
        self.fns = {f.name: f for f in prog.fns}
        for f in prog.fns:
            self.slot_types = {}
            for i, p in enumerate(f.params):
                self.slot_types[i] = p.ty
            self.ret = f.ret
            self.in_main = False
            for s in f.body.stmts:
                self.stmt(s)
            if f.ret is not None and not always_returns(f.body.stmts):
                self.error(f"{f.name}은(는) {f.ret}을(를) 돌려줘야 하는데 return 없이 끝나는 경로가 있다", f)
        self.slot_types = {}
        self.ret = None
        self.in_main = True
        for s in prog.main:
            self.stmt(s)
        return self.errors

    def expect(self, ty, want, node, what):
        if ty != "?" and ty != want:
            self.error(f"{what}: {want} 타입이 필요한데 {ty} 타입이다", node)

    # ---- 문장 ----
    def stmt(self, s):
        if isinstance(s, A.Let):
            ty = self.expr(s.init)
            if ty == "void":
                self.error("값을 돌려주지 않는 함수의 결과로 변수를 만들 수 없다", s.init)
                ty = "?"
            if s.declared is not None:
                self.expect(ty, s.declared, s.init, f"{s.name}의 초기값")
                ty = s.declared
            if s.slot is not None:
                self.slot_types[s.slot] = ty
        elif isinstance(s, A.Assign):
            ty = self.expr(s.value)
            if s.slot is not None and s.slot in self.slot_types:
                self.expect(ty, self.slot_types[s.slot], s.value, f"{s.name}에 넣는 값")
        elif isinstance(s, A.Block):
            for t in s.stmts:
                self.stmt(t)
        elif isinstance(s, A.If):
            self.expect(self.expr(s.cond), "bool", s.cond, "if 조건")
            self.stmt(s.then)
            if s.else_ is not None:
                self.stmt(s.else_)
        elif isinstance(s, A.While):
            self.expect(self.expr(s.cond), "bool", s.cond, "while 조건")
            self.stmt(s.body)
        elif isinstance(s, A.Return):
            if self.in_main:
                if s.value is not None:
                    self.error("최상위 코드의 return에는 값을 쓸 수 없다", s)
            elif self.ret is None and s.value is not None:
                self.error("반환 타입이 없는 함수가 값을 돌려준다", s)
            elif self.ret is not None and s.value is None:
                self.error(f"{self.ret} 값을 돌려줘야 한다", s)
            elif s.value is not None:
                self.expect(self.expr(s.value), self.ret, s.value, "반환값")
        elif isinstance(s, A.Print):
            self.expect(self.expr(s.value), "int", s.value, "print의 인자")
        elif isinstance(s, A.ExprStmt):
            self.expr(s.expr)
        else:
            raise TypeError(s)

    # ---- 식 ----
    def expr(self, e):
        e.ty = self._expr(e)
        return e.ty

    def _expr(self, e):
        if isinstance(e, A.IntLit):
            return "int"
        if isinstance(e, A.BoolLit):
            return "bool"
        if isinstance(e, A.Name):
            return self.slot_types.get(e.slot, "?")
        if isinstance(e, A.Unary):
            t = self.expr(e.operand)
            want = "int" if e.op == "-" else "bool"
            self.expect(t, want, e.operand, f"단항 {e.op}의 피연산자")
            return want
        if isinstance(e, A.Binary):
            lt, rt = self.expr(e.left), self.expr(e.right)
            if e.op in ARITH or e.op in ORDER:
                self.expect(lt, "int", e.left, f"{e.op}의 왼쪽")
                self.expect(rt, "int", e.right, f"{e.op}의 오른쪽")
                return "int" if e.op in ARITH else "bool"
            if e.op in LOGIC:
                self.expect(lt, "bool", e.left, f"{e.op}의 왼쪽")
                self.expect(rt, "bool", e.right, f"{e.op}의 오른쪽")
                return "bool"
            if e.op in EQUAL:
                if "?" not in (lt, rt) and (lt != rt or lt == "void"):
                    self.error(f"{e.op} 양쪽 타입이 다르다: {lt}, {rt}", e)
                return "bool"
        if isinstance(e, A.Call):
            f = self.fns.get(e.callee)
            arg_types = [self.expr(a) for a in e.args]
            if f is None or len(f.params) != len(e.args):
                return "?"                     # resolver가 이미 오류를 냈다
            for i, (p, t, a) in enumerate(zip(f.params, arg_types, e.args), 1):
                self.expect(t, p.ty, a, f"{e.callee}의 {i}번째 인자")
            return f.ret or "void"
        raise TypeError(e)


def analyze(prog):
    """이름 해석과 타입 검사를 차례로 돌린다. 오류 목록을 돌려준다."""
    from .resolver import Resolver
    errors = Resolver().resolve(prog)
    errors += TypeChecker().check(prog)
    return sorted(errors, key=lambda e: (e.line, e.col))
