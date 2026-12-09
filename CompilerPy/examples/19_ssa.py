"""19편: 지배자, 지배 경계, SSA."""
from mini.cfg import IRMachine, build_cfg, dump_cfg
from mini.driver import front, run_interp
from mini.ir import lower_program
from mini.ssa import dominance_frontiers, dominators, from_ssa, to_ssa

src = """\
fn collatz(n: int) -> int {
    let steps = 0;
    while n != 1 {
        if n % 2 == 0 {
            n = n / 2;
        } else {
            n = 3 * n + 1;
        }
        steps = steps + 1;
    }
    return steps;
}
print(collatz(27));
"""
fns = lower_program(front(src))
cfg = build_cfg(fns[1])
print(dump_cfg(cfg))
idom = dominators(cfg)
df = dominance_frontiers(cfg, idom)
print("--- 직속 지배자와 지배 경계 ---")
for l in cfg.blocks:
    print(f"{l:<10} idom={idom[l]:<10} DF={sorted(df[l])}")
print(f"--- SSA (phi {to_ssa(cfg)}개) ---")
print(dump_cfg(cfg))
main = build_cfg(fns[0])
print("SSA 상태로 실행:", IRMachine([main, cfg]).run(), "인터프리터:", run_interp(src))
print(f"--- SSA 되돌리기 (쪼갠 임계 간선 {from_ssa(cfg)}개) ---")
print(dump_cfg(cfg))
print("되돌린 뒤 실행:", IRMachine([main, cfg]).run())
