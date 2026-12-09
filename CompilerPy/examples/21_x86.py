"""21편: x86-64 어셈블리 생성과 실행(리눅스, WSL)."""
from mini.driver import compile_asm, run_asm, run_interp, wsl_available

src = """\
fn sum_to(n: int) -> int {
    let s = 0;
    let i = 1;
    while i <= n {
        s = s + i;
        i = i + 1;
    }
    return s;
}
print(sum_to(100));
print(-17 / 5);
print(-17 % 5);
"""
asm = compile_asm(src)
start = asm.index("    .globl mini_sum_to")
print(asm[start:asm.index("\n\n", start)])
if wsl_available():
    print("--- 실행 ---")
    print("네이티브:", run_asm(asm), "인터프리터:", run_interp(src))
