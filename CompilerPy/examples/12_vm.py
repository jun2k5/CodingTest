"""12편: 바이트코드와 스택 VM."""
from mini.bytecode import compile_program, disassemble
from mini.driver import front
from mini import vm

src = "let x = 2 + 3 * 4;\nprint(x - 1);\n"
codes = compile_program(front(src))
print(disassemble(codes[0]))
print("--- 실행 추적 ---")
out, n, trace = vm.run(codes, trace=True)
print("\n".join(trace))
print("출력:", out, f"실행한 명령 {n}개")
