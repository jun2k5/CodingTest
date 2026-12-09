import pytest

from mini.ast import sexpr
from mini.driver import CompileFailed, front
from mini.errors import CompileError
from mini.lexer import tokenize
from mini.parser import parse_expr, parse_with_errors
from mini.rd_expr import parse_expr_rd


def texts(s):
    return [t.text for t in tokenize(s)][:-1]


def test_longest_match():
    assert texts("a<=b->c!=d") == ["a", "<=", "b", "->", "c", "!=", "d"]


def test_keyword_prefix_is_identifier():
    kinds = [(t.kind, t.text) for t in tokenize("if iffy")][:-1]
    assert kinds == [("kw", "if"), ("ident", "iffy")]


def test_lex_error_position():
    with pytest.raises(CompileError) as e:
        tokenize("let x = 1;\nlet y = @;")
    assert (e.value.line, e.value.col) == (2, 9)


@pytest.mark.parametrize("src,tree", [
    ("1 + 2 * 3", "(+ 1 (* 2 3))"),
    ("1 - 2 - 3", "(- (- 1 2) 3)"),
    ("-2 * 3", "(* (- 2) 3)"),
    ("a || b && c", "(|| a (&& b c))"),
    ("f(1, 2 + 3)", "(call f 1 (+ 2 3))"),
])
def test_precedence(src, tree):
    assert sexpr(parse_expr(src)) == tree
    assert parse_expr(src) == parse_expr_rd(src)


def test_recovery_reports_several_errors():
    _, errors = parse_with_errors("let a = ;\nlet b = 2;\nlet c = * 3;\nprint(b);\n")
    assert [e.line for e in errors] == [1, 3]


@pytest.mark.parametrize("src,msg", [
    ("print(x);", "정의되지 않은 변수 x"),
    ("let a = 1; let a = 2;", "이미 선언"),
    ("fn f(a: int) -> int { return a; } print(f());", "인자 1개"),
    ("let x = 1 + true;", "int 타입이 필요한데 bool"),
    ("fn f(n: int) -> int { if n > 0 { return 1; } }", "return 없이"),
    ("print(1 < 2);", "print의 인자"),
    ("fn main() {}", "main은"),
])
def test_semantic_errors(src, msg):
    with pytest.raises(CompileFailed) as e:
        front(src)
    assert any(msg in err.msg for err in e.value.errors)


def test_shadowing_is_allowed():
    front("let x = 1; { let x = true; if x { print(1); } } print(x);")
