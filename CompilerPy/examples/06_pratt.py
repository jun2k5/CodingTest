"""06편: Pratt 파서가 결합력으로 트리를 정하는 과정."""
from mini.ast import sexpr
from mini.parser import BINARY_BP, PREFIX_BP, Parser
from mini.lexer import tokenize

print("결합력:", BINARY_BP, "단항:", PREFIX_BP)


class Traced(Parser):
    depth = 0

    def expr(self, min_bp=0):
        print("  " * Traced.depth + f"expr(min_bp={min_bp})  다음 토큰 {self.peek().text!r}")
        Traced.depth += 1
        try:
            e = super().expr(min_bp)
        finally:
            Traced.depth -= 1
        print("  " * Traced.depth + f"=> {sexpr(e)}")
        return e


Traced(tokenize("1 + 2 * 3 - 4")).expr()

print("--- 예 ---")
for s in ["1 - 2 - 3", "2 * 3 + 4 * 5", "-2 * 3", "- -1", "1 + 2 < 3 + 4 && x", "a || b && c"]:
    print(f"{s:<22} → {sexpr(Parser(tokenize(s)).expr())}")
