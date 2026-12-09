"""01편: 소스 하나가 단계를 지나며 어떤 산출물이 되는지 크기를 잰다."""
from mini import ast as A
from mini.bytecode import compile_program
from mini.driver import compile_asm, front, run_native, to_cfgs, wsl_available
from mini.lexer import tokenize
from examples._common import load, title

src = load("fib")
title("소스")
print(f"{len(src.splitlines())}줄, {len(src)}글자")

toks = tokenize(src)
title("1. 렉서 → 토큰")
print(f"토큰 {len(toks)}개, 앞 8개: {toks[:8]}")

prog = front(src)
title("2. 파서 → AST, 3. 의미 분석")
print(A.dump(prog).splitlines()[1])
print(f"함수 {len(prog.fns)}개, 최상위 문장 {len(prog.main)}개")

codes = compile_program(prog)
title("4-a. 바이트코드(스택 VM용)")
print(f"명령 {sum(len(c.instrs) for c in codes)}개")

cfgs = to_cfgs(prog)
title("4-b. 3주소 코드 IR")
print(f"블록 {sum(len(c.blocks) for c in cfgs)}개, 명령 {sum(c.instr_count() for c in cfgs)}개")

asm = compile_asm(src)
title("5. x86-64 어셈블리")
print(f"{len(asm.splitlines())}줄")

if wsl_available():
    title("6. gcc로 링크해 실행")
    print(" ".join(run_native(src)))
