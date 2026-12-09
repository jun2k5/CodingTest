from pathlib import Path

import pytest

from mini import cfg as cfgmod
from mini.driver import compile_asm, run_asm, run_interp, run_ir, run_vm, wsl_available
from mini.errors import MiniRuntimeError
from mini.fuzz import random_program

PROGRAMS = sorted((Path(__file__).parent.parent / "programs").glob("*.mini"))
EXPECTED = {
    "fib.mini": ["0", "1", "1", "2", "3", "5", "8", "13", "21", "34"],
    "gcd.mini": ["21", "25", "-3", "-1"],
    "consts.mini": ["42", "42", "52", "62"],
}
RUNNERS = [run_interp, run_vm, lambda s: run_ir(s), lambda s: run_ir(s, opt=True),
           lambda s: run_ir(s, ssa_roundtrip=True), lambda s: run_ir(s, opt=True, ssa_roundtrip=True)]


@pytest.mark.parametrize("path", PROGRAMS, ids=lambda p: p.name)
def test_programs_all_runners(path):
    src = path.read_text(encoding="utf-8")
    for run in RUNNERS:
        assert run(src) == EXPECTED[path.name]


@pytest.mark.parametrize("seed", range(150))
def test_fuzz_python_runners_agree(seed):
    src = random_program(seed)
    ref = run_interp(src)
    for run in RUNNERS[1:]:
        assert run(src) == ref


def test_stale_phi_bug_is_fixed():
    small = "let x = 14;\nif x > 0 {\n    x = -11;\n}\nprint(x);\n"
    assert run_ir(small, opt=True, ssa_roundtrip=True) == ["-11"]
    cfgmod.PRUNE_STALE_PHI = False
    try:
        assert run_ir(small, opt=True, ssa_roundtrip=True) == ["14"]   # 끄면 틀린 값
    finally:
        cfgmod.PRUNE_STALE_PHI = True


def test_division_by_zero_is_kept():
    src = "let z = 0;\nlet q = 10 / z;\nprint(1);\n"
    for run in RUNNERS:
        with pytest.raises(MiniRuntimeError):
            run(src)


def test_wraparound():
    assert run_interp("print(9223372036854775807 + 1);") == ["-9223372036854775808"]


@pytest.mark.skipif(not wsl_available(), reason="WSL/gcc 없음")
@pytest.mark.parametrize("path", PROGRAMS, ids=lambda p: p.name)
def test_native(path):
    src = path.read_text(encoding="utf-8")
    assert run_asm(compile_asm(src)) == EXPECTED[path.name]


@pytest.mark.skipif(not wsl_available(), reason="WSL/gcc 없음")
def test_native_fuzz():
    for seed in range(15):
        src = random_program(seed)
        assert run_asm(compile_asm(src)) == run_interp(src)
