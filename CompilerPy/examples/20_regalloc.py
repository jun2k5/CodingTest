"""20편: 선형 스캔 레지스터 할당."""
from mini.cfg import build_cfg, dump_cfg
from mini.driver import front
from mini.ir import lower_program
from mini.opt import optimize
from mini.regalloc import allocate, number

src = """\
fn mix(a: int, b: int, c: int) -> int {
    let x = a + b;
    let y = b * c;
    let z = x - y;
    let w = x * z;
    return w + y;
}
print(mix(1, 2, 3));
"""
cfg = build_cfg(lower_program(front(src))[1])
optimize(cfg)
_, flat = number(cfg)
for p, ins in flat:
    print(f"{p:3}  {ins}")
for k in (4, 2):
    regs = [f"R{i}" for i in range(k)]
    loc, nstack, iv = allocate(cfg, regs)
    print(f"--- 레지스터 {k}개 ---")
    for v, (s, e) in sorted(iv.items(), key=lambda kv: kv[1]):
        bar = "".join("█" if s <= p <= e else "·" for p in range(-1, flat[-1][0] + 1))
        kind, where = loc[v]
        print(f"{v:<4} [{s:3},{e:3}] {bar}  → {where if kind == 'reg' else f'스택[{where}]'}")
    print(f"스택으로 보낸 변수 {nstack}개")
