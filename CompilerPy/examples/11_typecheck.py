"""11편: 타입 검사."""
from mini.errors import format_error
from mini.parser import parse
from mini.typecheck import analyze

src = """\
fn half(n: int) -> int {
    if n > 0 {
        return n / 2;
    }
}
fn is_even(n: int) -> bool {
    return n % 2 == 0;
}
fn log(n: int) {
    print(n);
}
let a = 1 + true;
let b: bool = 3;
if a { print(1); }
let c = is_even(4) + 1;
let d = log(3);
print(is_even(2));
let e = 1 == true;
let f = !5;
"""
for e in analyze(parse(src)):
    print(format_error(src, e))

print("--- 식마다 붙은 타입 ---")
p = parse("let x = 1 + 2 * 3 < 10 && true;")
analyze(p)


def show(e, depth=0):
    from mini import ast as A
    print("  " * depth + f"{A.sexpr(e)} : {e.ty}")
    for c in (getattr(e, "left", None), getattr(e, "right", None), getattr(e, "operand", None)):
        if c is not None:
            show(c, depth + 1)


show(p.main[0].init)
