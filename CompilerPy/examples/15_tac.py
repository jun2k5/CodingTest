"""15편: 3주소 코드. 식을 한 번에 연산 하나씩으로 풀어 쓴다."""
from mini.driver import front
from mini.ir import dump_linear, lower_program

src = """\
fn poly(x: int) -> int {
    return 3 * x * x + 2 * x - 7;
}
let a = poly(2);
if a > 0 && a < 100 {
    print(a);
}
"""
for fn in lower_program(front(src)):
    print(dump_linear(fn))
    print()
