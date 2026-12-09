"""05편: 우선순위 단계마다 함수를 둔 재귀 하강 파서."""
from mini.ast import sexpr
from mini.parser import parse_expr
from mini.rd_expr import RDExprParser, parse_expr_rd
from mini.lexer import tokenize

exprs = ["1 + 2 * 3", "(1 + 2) * 3", "1 - 2 - 3", "-x * y", "a < b == c < d",
         "!ok || n % 2 == 0 && n > 0", "f(1, g(2) + 3)"]
for s in exprs:
    rd = parse_expr_rd(s)
    print(f"{s:<28} → {sexpr(rd)}")

print("--- 호출 흐름 (1 + 2 * 3) ---")
depth = 0


class Traced(RDExprParser):
    pass


for name in ["or_expr", "and_expr", "equality", "compare", "additive", "term", "unary", "primary"]:
    orig = getattr(RDExprParser, name)

    def make(orig, name):
        def f(self):
            global depth
            print("  " * depth + name + f"  (다음 토큰 {self.peek().text!r})")
            depth += 1
            try:
                return orig(self)
            finally:
                depth -= 1
        return f
    setattr(Traced, name, make(orig, name))

p = Traced(tokenize("1 + 2 * 3"))
p.or_expr()

print("--- Pratt 파서와 같은 트리인가 ---")
print(all(parse_expr(s) == parse_expr_rd(s) for s in exprs))
