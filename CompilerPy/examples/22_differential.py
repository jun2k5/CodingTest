"""22편: 실행기 6개의 결과를 비교하는 차등 테스트."""
from mini.driver import compile_asm, run_asm, run_interp, run_ir, run_vm, wsl_available
from mini.fuzz import random_program
from examples._common import ROOT

RUNNERS = {
    "interp": run_interp,
    "vm": run_vm,
    "ir": lambda s: run_ir(s),
    "ir-O": lambda s: run_ir(s, opt=True),
    "ssa-O": lambda s: run_ir(s, opt=True, ssa_roundtrip=True),
}

print("--- programs/*.mini ---")
for path in sorted((ROOT / "programs").glob("*.mini")):
    src = path.read_text(encoding="utf-8")
    results = {k: f(src) for k, f in RUNNERS.items()}
    if wsl_available():
        results["native"] = run_asm(compile_asm(src))
    same = len({tuple(v) for v in results.values()}) == 1
    print(f"{path.name:<12} 실행기 {len(results)}개 {'일치' if same else '불일치'}  출력 {len(results['interp'])}줄")

print("--- 무작위 프로그램 ---")
print(random_program(7))
N = 300
bad = 0
for seed in range(N):
    src = random_program(seed)
    ref = run_interp(src)
    for k, f in RUNNERS.items():
        if f(src) != ref:
            bad += 1
            print("불일치", seed, k)
print(f"Python 실행기 5개, 프로그램 {N}개: 불일치 {bad}건")

print("--- phi 정리를 끄면 (버그 재현) ---")
from mini import cfg as cfgmod
cfgmod.PRUNE_STALE_PHI = False
found = [seed for seed in range(N) if run_ir(random_program(seed), opt=True, ssa_roundtrip=True)
         != run_interp(random_program(seed))]
print(f"ssa-O 불일치 seed: {found}")
small = "let x = 14;\nif x > 0 {\n    x = -11;\n}\nprint(x);\n"
from mini.cfg import build_cfg, dump_cfg
from mini.driver import front
from mini.ir import lower_program
from mini.opt import const_prop, simplify_cfg
from mini.ssa import to_ssa
c = build_cfg(lower_program(front(small))[0])
to_ssa(c)
const_prop(c)
print("[줄인 재현 코드]", small.replace("\n", " "))
print(dump_cfg(c))
simplify_cfg(c)
print("[블록 합친 뒤]")
print(dump_cfg(c))
print("인터프리터:", run_interp(small), "ssa-O:", run_ir(small, opt=True, ssa_roundtrip=True))
cfgmod.PRUNE_STALE_PHI = True
print("정리를 켜면 ssa-O:", run_ir(small, opt=True, ssa_roundtrip=True))

if wsl_available():
    M = 40
    bad = 0
    for seed in range(M):
        src = random_program(seed)
        if run_asm(compile_asm(src)) != run_interp(src):
            bad += 1
            print("네이티브 불일치", seed)
    print(f"네이티브, 프로그램 {M}개: 불일치 {bad}건")
