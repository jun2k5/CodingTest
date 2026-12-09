"""17편: 상수 전파와 상수 접기."""
from mini.cfg import IRMachine, build_cfg, dump_cfg
from mini.driver import front
from mini.ir import lower_program
from mini.opt import const_prop, copy_prop, dce, optimize, simplify_cfg
from examples._common import load

src = load("consts")
cfg = build_cfg(lower_program(front(src))[0])
print(dump_cfg(cfg, show_edges=False))
print()
print(f"const_prop: {const_prop(cfg)}곳 바꿈")
print(dump_cfg(cfg, show_edges=False))

print("--- 0으로 나누기는 접지 않는다 ---")
src2 = "let z = 0;\nlet bad = 10 / z;\nprint(1);\n"
c2 = build_cfg(lower_program(front(src2))[0])
optimize(c2)
print(dump_cfg(c2, show_edges=False))

print("--- 경로마다 값이 다르면 상수가 아니다 ---")
src3 = "fn f(n: int) -> int {\n  let x = 1;\n  if n > 0 { x = 2; }\n  let y = 5;\n  return x + y;\n}\nprint(f(1));\n"
c3 = build_cfg(lower_program(front(src3))[1])
optimize(c3)
print(dump_cfg(c3, show_edges=False))

print("--- 모든 패스를 고정점까지 돌린 main ---")
log = []
cfg = build_cfg(lower_program(front(src))[0])
optimize(cfg, log)
print(log)
print(dump_cfg(cfg, show_edges=False))
print("결과 같은가:", IRMachine([cfg]).run() == IRMachine([build_cfg(lower_program(front(src))[0])]).run())
