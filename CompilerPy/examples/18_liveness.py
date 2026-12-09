"""18편: 생존 변수 분석과 죽은 코드 제거."""
from mini.cfg import build_cfg, dump_cfg
from mini.dataflow import liveness
from mini.driver import front
from mini.ir import lower_program
from mini.opt import const_prop, dce
from examples._common import load

prog = front(load("gcd"))
cfg = build_cfg(lower_program(prog)[1])
print(dump_cfg(cfg, show_edges=False))
live_in, live_out, rounds = liveness(cfg)
print(f"--- 생존 변수 ({rounds}번 반복해 수렴) ---")
for l in cfg.blocks:
    print(f"{l:<10} in={sorted(live_in[l])}  out={sorted(live_out[l])}")

print("--- 죽은 코드 제거 ---")
src = """\
fn f(a: int, b: int) -> int {
    let unused = a * b;
    let t = a + 1;
    let q = a / b;
    t = t * 2;
    return a;
}
print(f(6, 3));
"""
c = build_cfg(lower_program(front(src))[1])
print(dump_cfg(c, show_edges=False))
print(f"dce: {dce(c)}개 지움")
print(dump_cfg(c, show_edges=False))
