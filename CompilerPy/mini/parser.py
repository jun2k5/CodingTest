"""파서: 문장은 재귀 하강, 식은 Pratt 파싱으로 읽는다.

오류가 나면 기록하고 다음 문장 경계까지 건너뛴 뒤 계속 읽는다(패닉 모드 복구).
"""
from . import ast as A
from .errors import CompileError
from .lexer import tokenize

INT_MAX = (1 << 63) - 1

# 이항 연산자의 결합력. 숫자가 클수록 먼저 묶인다. 모두 왼쪽 결합이다.
BINARY_BP = {
    "||": 1,
    "&&": 2,
    "==": 3, "!=": 3,
    "<": 4, "<=": 4, ">": 4, ">=": 4,
    "+": 5, "-": 5,
    "*": 6, "/": 6, "%": 6,
}
PREFIX_BP = 7          # 단항 -, !

STMT_START = {"let", "if", "while", "return", "print", "fn"}


class Parser:
    def __init__(self, tokens):
        self.toks = tokens
        self.i = 0
        self.errors = []

    # ---- 토큰 다루기 ----
    def peek(self, k=0):
        return self.toks[min(self.i + k, len(self.toks) - 1)]

    def at(self, text):
        t = self.peek()
        return t.kind in ("op", "kw") and t.text == text

    def advance(self):
        t = self.peek()
        if t.kind != "eof":
            self.i += 1
        return t

    def expect(self, text, what=None):
        if self.at(text):
            return self.advance()
        t = self.peek()
        got = "파일 끝" if t.kind == "eof" else repr(t.text)
        raise CompileError(f"{what or repr(text)}이(가) 필요하다(실제: {got})",
                           t.line, t.col, "parse")

    def expect_ident(self, what="이름"):
        t = self.peek()
        if t.kind != "ident":
            got = "파일 끝" if t.kind == "eof" else repr(t.text)
            raise CompileError(f"{what}이 필요하다(실제: {got})", t.line, t.col, "parse")
        return self.advance()

    # ---- 오류 복구 ----
    def synchronize(self):
        """문장 경계(; 다음, 또는 문장을 시작하는 키워드·} 앞)까지 건너뛴다."""
        while self.peek().kind != "eof":
            if self.at(";"):
                self.advance()
                return
            if self.at("}") or (self.peek().kind == "kw" and self.peek().text in STMT_START):
                return
            self.advance()

    # ---- 최상위 ----
    def program(self):
        fns, main = [], []
        while self.peek().kind != "eof":
            start = self.i
            try:
                if self.at("fn"):
                    fns.append(self.fn_decl())
                else:
                    main.append(self.statement())
            except CompileError as e:
                self.errors.append(e)
                self.synchronize()
                if self.i == start:          # 한 토큰도 못 넘겼으면 강제로 넘긴다
                    self.advance()
        return A.Program(1, 1, fns, main)

    def type_name(self):
        t = self.peek()
        if t.kind == "kw" and t.text in ("int", "bool"):
            return self.advance().text
        raise CompileError(f"타입(int, bool)이 필요하다(실제: {t.text!r})",
                           t.line, t.col, "parse")

    def fn_decl(self):
        kw = self.expect("fn")
        name = self.expect_ident("함수 이름").text
        self.expect("(")
        params = []
        if not self.at(")"):
            while True:
                p = self.expect_ident("매개변수 이름")
                self.expect(":")
                params.append(A.Param(p.text, self.type_name(), p.line, p.col))
                if not self.at(","):
                    break
                self.advance()
        self.expect(")")
        ret = None
        if self.at("->"):
            self.advance()
            ret = self.type_name()
        body = self.block()
        return A.FnDecl(kw.line, kw.col, name, params, ret, body)

    # ---- 문장 ----
    def block(self):
        lb = self.expect("{")
        stmts = []
        while not self.at("}") and self.peek().kind != "eof":
            start = self.i
            try:
                stmts.append(self.statement())
            except CompileError as e:
                self.errors.append(e)
                self.synchronize()
                if self.i == start:
                    self.advance()
        self.expect("}", "블록을 닫는 '}'")
        return A.Block(lb.line, lb.col, stmts)

    def statement(self):
        t = self.peek()
        if self.at("fn"):
            raise CompileError("함수는 최상위에서만 정의할 수 있다", t.line, t.col, "parse")
        if self.at("let"):
            self.advance()
            name = self.expect_ident("변수 이름").text
            declared = None
            if self.at(":"):
                self.advance()
                declared = self.type_name()
            self.expect("=")
            init = self.expr()
            self.expect(";")
            return A.Let(t.line, t.col, name, declared, init)
        if self.at("if"):
            return self.if_stmt()
        if self.at("while"):
            self.advance()
            cond = self.expr()
            return A.While(t.line, t.col, cond, self.block())
        if self.at("return"):
            self.advance()
            value = None if self.at(";") else self.expr()
            self.expect(";")
            return A.Return(t.line, t.col, value)
        if self.at("print"):
            self.advance()
            self.expect("(")
            value = self.expr()
            self.expect(")")
            self.expect(";")
            return A.Print(t.line, t.col, value)
        if self.at("{"):
            return self.block()
        if t.kind == "ident" and self.peek(1).kind == "op" and self.peek(1).text == "=":
            self.advance()
            self.advance()
            value = self.expr()
            self.expect(";")
            return A.Assign(t.line, t.col, t.text, value)
        e = self.expr()
        self.expect(";")
        return A.ExprStmt(t.line, t.col, e)

    def if_stmt(self):
        t = self.expect("if")
        cond = self.expr()
        then = self.block()
        else_ = None
        if self.at("else"):
            self.advance()
            else_ = self.if_stmt() if self.at("if") else self.block()
        return A.If(t.line, t.col, cond, then, else_)

    # ---- 식: Pratt 파싱 ----
    def expr(self, min_bp=0):
        left = self.prefix()
        while True:
            t = self.peek()
            bp = BINARY_BP.get(t.text) if t.kind == "op" else None
            if bp is None or bp < min_bp:
                return left
            self.advance()
            right = self.expr(bp + 1)          # +1이라서 같은 결합력은 왼쪽에 묶인다
            left = A.Binary(t.line, t.col, t.text, left, right)

    def prefix(self):
        t = self.advance()
        if t.kind == "int":
            v = int(t.text)
            if v > INT_MAX:
                raise CompileError(f"정수 {t.text}가 64비트 범위를 넘는다", t.line, t.col, "parse")
            return A.IntLit(t.line, t.col, v)
        if t.kind == "kw" and t.text in ("true", "false"):
            return A.BoolLit(t.line, t.col, t.text == "true")
        if t.kind == "ident":
            if self.at("("):
                return self.call(t)
            return A.Name(t.line, t.col, t.text)
        if t.kind == "op" and t.text in ("-", "!"):
            return A.Unary(t.line, t.col, t.text, self.expr(PREFIX_BP))
        if t.kind == "op" and t.text == "(":
            e = self.expr()
            self.expect(")", "닫는 괄호 ')'")
            return e
        got = "파일 끝" if t.kind == "eof" else repr(t.text)
        raise CompileError(f"식이 필요하다(실제: {got})", t.line, t.col, "parse")

    def call(self, name_tok):
        self.expect("(")
        args = []
        if not self.at(")"):
            while True:
                args.append(self.expr())
                if not self.at(","):
                    break
                self.advance()
        self.expect(")", "닫는 괄호 ')'")
        return A.Call(name_tok.line, name_tok.col, name_tok.text, args)


def parse_with_errors(src):
    """(Program, 오류 목록)을 돌려준다. 오류가 있어도 끝까지 읽는다."""
    p = Parser(tokenize(src))
    prog = p.program()
    return prog, p.errors


def parse(src):
    prog, errors = parse_with_errors(src)
    if errors:
        raise errors[0]
    return prog


def parse_expr(src):
    p = Parser(tokenize(src))
    e = p.expr()
    if p.peek().kind != "eof":
        t = p.peek()
        raise CompileError(f"식 뒤에 남은 토큰: {t.text!r}", t.line, t.col, "parse")
    return e
