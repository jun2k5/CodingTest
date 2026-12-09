"""14편: 함수 호출과 프레임. 인터프리터와 VM의 작업량을 비교한다."""
import time

from mini import vm
from mini.bytecode import compile_program, disassemble
from mini.driver import front
from mini.interp import Interpreter

src = """\
fn add3(a: int, b: int, c: int) -> int {
    let s = a + b;
    return s + c;
}
print(add3(1, 2, 3));
"""
codes = compile_program(front(src))
print(disassemble(codes[1]))
out, n, trace = vm.run(codes, trace=True)
print("--- CALL과 RET 주변 ---")
print("\n".join(trace))

print("--- fib(20): 인터프리터 vs VM ---")
big = "fn fib(n: int) -> int { if n < 2 { return n; } return fib(n - 1) + fib(n - 2); }\nprint(fib(20));"
prog = front(big)
t0 = time.perf_counter()
it = Interpreter(prog)
r1 = it.run()
t1 = time.perf_counter()
r2, executed = vm.run(compile_program(prog))
t2 = time.perf_counter()
print(f"결과 {r1} {r2}")
print(f"인터프리터: 노드 방문 {it.steps}회, VM: 명령 실행 {executed}회")
print("# 실행마다 다름")
print(f"인터프리터 {t1 - t0:.3f}s, VM {t2 - t1:.3f}s")
