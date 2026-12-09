"""렉서: 소스 문자열을 토큰 목록으로 바꾼다. 손으로 짠 스캐너다."""
from dataclasses import dataclass

from .errors import CompileError

KEYWORDS = {"fn", "let", "if", "else", "while", "return", "print",
            "true", "false", "int", "bool"}

# 두 글자 연산자를 한 글자보다 먼저 본다(최장 일치).
TWO_CHAR = {"==", "!=", "<=", ">=", "&&", "||", "->"}
ONE_CHAR = set("+-*/%=<>!(){},;:")


@dataclass
class Token:
    kind: str      # "int", "ident", "kw", "op", "eof"
    text: str
    line: int
    col: int

    def __repr__(self):
        return f"{self.kind}:{self.text!r}@{self.line}:{self.col}"


class Lexer:
    def __init__(self, src):
        self.src = src
        self.pos = 0
        self.line = 1
        self.col = 1

    def peek(self, k=0):
        i = self.pos + k
        return self.src[i] if i < len(self.src) else ""

    def advance(self):
        ch = self.src[self.pos]
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return ch

    def skip_space_and_comments(self):
        while True:
            ch = self.peek()
            if ch in (" ", "\t", "\r", "\n"):
                self.advance()
            elif ch == "/" and self.peek(1) == "/":
                while self.peek() not in ("", "\n"):
                    self.advance()
            else:
                return

    def next_token(self):
        self.skip_space_and_comments()
        line, col = self.line, self.col
        ch = self.peek()
        if ch == "":
            return Token("eof", "", line, col)
        if ch.isdigit():
            start = self.pos
            while self.peek().isdigit():
                self.advance()
            if self.peek().isalpha() or self.peek() == "_":
                end = self.pos
                while end < len(self.src) and (self.src[end].isalnum() or self.src[end] == "_"):
                    end += 1
                raise CompileError(f"숫자 뒤에 글자가 붙었다: {self.src[start:end]!r}",
                                   line, col, "lex")
            return Token("int", self.src[start:self.pos], line, col)
        if ch.isalpha() or ch == "_":
            start = self.pos
            while self.peek().isalnum() or self.peek() == "_":
                self.advance()
            text = self.src[start:self.pos]
            return Token("kw" if text in KEYWORDS else "ident", text, line, col)
        two = ch + self.peek(1)
        if two in TWO_CHAR:
            self.advance()
            self.advance()
            return Token("op", two, line, col)
        if ch in ONE_CHAR:
            self.advance()
            return Token("op", ch, line, col)
        raise CompileError(f"알 수 없는 문자 {ch!r}", line, col, "lex")

    def tokens(self):
        out = []
        while True:
            tok = self.next_token()
            out.append(tok)
            if tok.kind == "eof":
                return out


def tokenize(src):
    return Lexer(src).tokens()
