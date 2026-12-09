"""단계를 이어 붙이는 도우미와 명령줄 진입점.

    python -m mini.driver run prog.mini          # 트리 순회 인터프리터
    python -m mini.driver vm prog.mini           # 바이트코드 VM
    python -m mini.driver ir prog.mini [-O]      # IR(CFG) 출력
    python -m mini.driver asm prog.mini          # x86-64 어셈블리 출력
    python -m mini.driver native prog.mini       # WSL에서 gcc로 빌드해 실행
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from . import bytecode, vm
from .cfg import IRMachine, build_cfg
from .errors import CompileError, format_error
from .interp import Interpreter
from .ir import lower_program
from .opt import optimize
from .parser import parse_with_errors
from .ssa import from_ssa, to_ssa
from .typecheck import analyze
from .x86 import gen_program

WSL_DISTRO = os.environ.get("MINI_WSL_DISTRO", "Ubuntu-24.04")


class CompileFailed(Exception):
    def __init__(self, errors):
        super().__init__(f"오류 {len(errors)}개")
        self.errors = errors


def front(src):
    """파싱과 의미 분석. 오류가 있으면 모두 모아 CompileFailed를 낸다."""
    prog, errors = parse_with_errors(src)
    if errors:
        raise CompileFailed(errors)
    errors = analyze(prog)
    if errors:
        raise CompileFailed(errors)
    return prog


def to_cfgs(prog, opt=False, ssa_roundtrip=False):
    cfgs = [build_cfg(f) for f in lower_program(prog)]
    for c in cfgs:
        if ssa_roundtrip:
            to_ssa(c)
        if opt:
            optimize(c)
        if ssa_roundtrip:
            from_ssa(c)
            if opt:
                optimize(c)
    return cfgs


def run_interp(src):
    return Interpreter(front(src)).run()


def run_vm(src):
    return vm.run(bytecode.compile_program(front(src)))[0]


def run_ir(src, opt=False, ssa_roundtrip=False):
    return IRMachine(to_cfgs(front(src), opt, ssa_roundtrip)).run()


def compile_asm(src, opt=True):
    return gen_program(to_cfgs(front(src), opt=opt))


def wsl_available():
    return shutil.which("wsl") is not None or shutil.which("gcc") is not None


def to_wsl_path(p):
    p = Path(p).resolve()
    drive = p.drive.rstrip(":").lower()
    return f"/mnt/{drive}" + p.as_posix()[len(p.drive):]


def run_asm(asm, keep_dir=None):
    """어셈블리를 gcc로 링크해 실행하고 출력 줄 목록을 돌려준다.

    Windows에서는 WSL 안의 gcc를 쓰고, 리눅스에서는 그 자리의 gcc를 쓴다.
    """
    d = Path(keep_dir or tempfile.mkdtemp(prefix="mini_"))
    d.mkdir(parents=True, exist_ok=True)
    (d / "out.s").write_text(asm, encoding="utf-8", newline="\n")
    if os.name == "nt":
        wd = to_wsl_path(d)
        cmd = ["wsl", "-d", WSL_DISTRO, "--", "bash", "-c",
               f"cd '{wd}' && gcc -o out out.s && ./out"]
    else:
        cmd = ["bash", "-c", f"cd '{d}' && gcc -o out out.s && ./out"]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise RuntimeError(f"네이티브 실행 실패({r.returncode}): {r.stderr.strip()}")
    return r.stdout.splitlines()


def run_native(src, opt=True):
    return run_asm(compile_asm(src, opt))


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    mode, path = argv[0], argv[1]
    src = Path(path).read_text(encoding="utf-8")
    opt = "-O" in argv
    try:
        if mode == "run":
            print("\n".join(run_interp(src)))
        elif mode == "vm":
            print("\n".join(run_vm(src)))
        elif mode == "ir":
            from .cfg import dump_cfg
            for c in to_cfgs(front(src), opt=opt):
                print(dump_cfg(c))
        elif mode == "asm":
            print(compile_asm(src, opt=True), end="")
        elif mode == "native":
            print("\n".join(run_native(src)))
        else:
            print(__doc__)
            return 2
    except CompileFailed as e:
        for err in e.errors:
            print(format_error(src, err), file=sys.stderr)
        return 1
    except CompileError as e:
        print(format_error(src, e), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
