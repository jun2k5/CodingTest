"""16편: 기본 블록과 제어 흐름 그래프."""
from mini.cfg import IRMachine, build_cfg, dump_cfg
from mini.driver import front
from mini.ir import lower_program
from examples._common import load

prog = front(load("gcd"))
fns = lower_program(prog)
is_prime = fns[2]
print("--- 선형 IR에서 리더(블록 시작) 표시 ---")
prev_term = True
for ins in is_prime.instrs:
    leader = ins.op == "label" or prev_term
    print(("▶ " if leader else "  ") + str(ins))
    prev_term = ins.is_terminator()
print()
cfg = build_cfg(is_prime)
print(dump_cfg(cfg))
print("--- 간선 ---")
for b in cfg.blocks.values():
    print(f"{b.label:<10} → {', '.join(s.label for s in b.succs) or '(끝)'}")
cfgs = [build_cfg(f) for f in fns]
print("IR 실행 결과:", IRMachine(cfgs).run())
