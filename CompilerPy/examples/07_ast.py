"""07편: AST 노드와 출력."""
from collections import Counter
from dataclasses import fields

from mini import ast as A
from mini.parser import parse
from examples._common import load

prog = parse(load("gcd"))
print(A.dump(prog.fns[0]))

print("--- 노드 하나의 필드 ---")
let = prog.fns[0].body.stmts[0].body.stmts[0]
print(type(let).__name__, [(f.name, getattr(let, f.name)) for f in fields(let) if f.name != "init"])
print("init =", let.init)


def walk(n):
    yield n
    for f in fields(n) if hasattr(n, "__dataclass_fields__") else []:
        v = getattr(n, f.name)
        for x in (v if isinstance(v, list) else [v]):
            if isinstance(x, A.Node):
                yield from walk(x)


print("--- 노드 종류별 개수 ---")
print(dict(Counter(type(n).__name__ for n in walk(prog))))

print("--- 괄호는 AST에 남지 않는다 ---")
print(A.sexpr(parse("print((((1 + 2))));").main[0].value))
