"""우선순위 단계마다 함수를 하나씩 두는 전통적인 재귀 하강 식 파서.

05편에서 문법 규칙이 함수로 옮겨지는 모습을 보이려고 따로 둔 것이다.
실제 컴파일러는 parser.py의 Pratt 파서를 쓴다. 두 파서는 같은 AST를 만든다.

    or_expr   = and_expr { "||" and_expr }
    and_expr  = equality { "&&" equality }
    equality  = compare  { ("==" | "!=") compare }
    compare   = additive { ("<" | "<=" | ">" | ">=") additive }
    additive  = term     { ("+" | "-") term }
    term      = unary    { ("*" | "/" | "%") unary }
    unary     = ("-" | "!") unary | primary
    primary   = INT | "true" | "false" | IDENT [ "(" args ")" ] | "(" or_expr ")"
"""
from . import ast as A
from .errors import CompileError
from .lexer import tokenize
from .parser import Parser


class RDExprParser(Parser):
    def binary_level(self, ops, next_level):
        left = next_level()
        while self.peek().kind == "op" and self.peek().text in ops:
            t = self.advance()
            right = next_level()
            left = A.Binary(t.line, t.col, t.text, left, right)
        return left

    def or_expr(self):
        return self.binary_level({"||"}, self.and_expr)

    def and_expr(self):
        return self.binary_level({"&&"}, self.equality)

    def equality(self):
        return self.binary_level({"==", "!="}, self.compare)

    def compare(self):
        return self.binary_level({"<", "<=", ">", ">="}, self.additive)

    def additive(self):
        return self.binary_level({"+", "-"}, self.term)

    def term(self):
        return self.binary_level({"*", "/", "%"}, self.unary)

    def unary(self):
        t = self.peek()
        if t.kind == "op" and t.text in ("-", "!"):
            self.advance()
            return A.Unary(t.line, t.col, t.text, self.unary())
        return self.primary()

    def primary(self):
        t = self.advance()
        if t.kind == "int":
            return A.IntLit(t.line, t.col, int(t.text))
        if t.kind == "kw" and t.text in ("true", "false"):
            return A.BoolLit(t.line, t.col, t.text == "true")
        if t.kind == "ident":
            if self.at("("):
                self.advance()
                args = []
                if not self.at(")"):
                    args.append(self.or_expr())
                    while self.at(","):
                        self.advance()
                        args.append(self.or_expr())
                self.expect(")")
                return A.Call(t.line, t.col, t.text, args)
            return A.Name(t.line, t.col, t.text)
        if t.kind == "op" and t.text == "(":
            e = self.or_expr()
            self.expect(")")
            return e
        raise CompileError(f"식이 필요하다(실제: {t.text!r})", t.line, t.col, "parse")


def parse_expr_rd(src):
    p = RDExprParser(tokenize(src))
    e = p.or_expr()
    if p.peek().kind != "eof":
        t = p.peek()
        raise CompileError(f"식 뒤에 남은 토큰: {t.text!r}", t.line, t.col, "parse")
    return e
