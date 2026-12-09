"""CFG(SSA가 아닌 형태)를 x86-64 어셈블리(GNU as, Intel 문법)로 바꾼다.

- 리눅스 System V AMD64 호출 규약을 따른다. 정수 인자는 rdi, rsi, rdx, rcx, r8, r9, 반환값은 rax.
- 변수는 callee-saved 레지스터(rbx, r12~r15)에 할당한다. 호출 전후에 따로 저장할 필요가 없다.
  모자라면 [rbp - n] 스택 칸에 둔다.
- rax, rcx, rdx, r10, r11은 명령 하나를 처리하는 동안만 쓰는 임시 레지스터다.
- print는 C 라이브러리의 printf("%ld\\n")를 부른다.
"""
from .regalloc import allocate

ALLOC_REGS = ["rbx", "r12", "r13", "r14", "r15"]
ARG_REGS = ["rdi", "rsi", "rdx", "rcx", "r8", "r9"]
SETCC = {"==": "sete", "!=": "setne", "<": "setl", "<=": "setle", ">": "setg", ">=": "setge"}


class CodegenError(Exception):
    pass


def sym(name):
    return "main" if name == "main" else f"mini_{name}"


class FunctionGen:
    def __init__(self, cfg, regs=ALLOC_REGS):
        self.cfg = cfg
        self.loc, self.nstack, _ = allocate(cfg, regs)
        self.saved = sorted({r for k, r in self.loc.values() if k == "reg"}, key=regs.index)
        self.lines = []

    def emit(self, s):
        self.lines.append("    " + s)

    def label(self, l):
        return f".L{self.cfg.name}_{l}"

    def operand(self, a):
        """피연산자를 어셈블리 표기로. 상수는 즉시값, 변수는 레지스터나 메모리."""
        if isinstance(a, int):
            return str(a)
        if a == "undef":
            return "0"
        kind, where = self.loc[a]
        if kind == "reg":
            return where
        return f"QWORD PTR [rbp - {8 * (len(self.saved) + where + 1)}]"

    def is_mem(self, s):
        return s.startswith("QWORD")

    def load(self, reg, a):
        src = self.operand(a)
        if isinstance(a, int) and not -2**31 <= a < 2**31:
            self.emit(f"movabs {reg}, {a}")
        elif src != reg:
            self.emit(f"mov {reg}, {src}")

    def store(self, d, reg):
        dst = self.operand(d)
        if dst != reg:
            self.emit(f"mov {dst}, {reg}")

    def gen(self):
        cfg = self.cfg
        if len(cfg.params) > len(ARG_REGS):
            raise CodegenError(f"{cfg.name}: 인자는 {len(ARG_REGS)}개까지만 지원한다")
        frame = 8 * self.nstack
        # 진입 시 rsp는 16의 배수 - 8. push rbp 뒤 16의 배수. 저장 레지스터와 스택 칸을 합쳐 16의 배수로 맞춘다.
        if (8 * len(self.saved) + frame) % 16:
            frame += 8
        out = [f"    .globl {sym(cfg.name)}", f"{sym(cfg.name)}:",
               "    push rbp", "    mov rbp, rsp"]
        out += [f"    push {r}" for r in self.saved]
        if frame:
            out.append(f"    sub rsp, {frame}")
        self.lines = out
        for p, r in zip(cfg.params, ARG_REGS):
            if p in self.loc:                    # 쓰이지 않는 매개변수는 할당되지 않는다
                self.store(p, r)
        blocks = list(cfg.blocks.values())
        for i, b in enumerate(blocks):
            nxt = blocks[i + 1].label if i + 1 < len(blocks) else None
            self.lines.append(f"{self.label(b.label)}:")
            for ins in b.instrs:
                self.instr(ins, nxt)
        self.lines.append(f"{self.label('ret')}:")
        if self.saved:
            self.emit(f"lea rsp, [rbp - {8 * len(self.saved)}]")
            for r in reversed(self.saved):
                self.emit(f"pop {r}")
        else:
            self.emit("mov rsp, rbp")
        self.emit("pop rbp")
        self.emit("ret")
        return self.lines

    def instr(self, ins, nxt):
        op = ins.op
        if op == "copy":
            if ins.dst not in self.loc:
                return
            src, dst = self.operand(ins.args[0]), self.operand(ins.dst)
            if isinstance(ins.args[0], int) and not -2**31 <= ins.args[0] < 2**31:
                self.emit(f"movabs rax, {ins.args[0]}")
                self.store(ins.dst, "rax")
            elif self.is_mem(src) and self.is_mem(dst):
                self.load("rax", ins.args[0])
                self.store(ins.dst, "rax")
            elif src != dst:
                self.emit(f"mov {dst}, {src}")
        elif op == "un":
            self.load("rax", ins.args[0])
            self.emit("neg rax" if ins.sym == "-" else "xor rax, 1")
            self.store(ins.dst, "rax")
        elif op == "bin":
            self.binop(ins)
        elif op == "call":
            if len(ins.args) > len(ARG_REGS):
                raise CodegenError(f"{ins.sym} 호출: 인자는 {len(ARG_REGS)}개까지만 지원한다")
            # 인자 값은 할당 레지스터(callee-saved)나 스택에 있으므로 인자 레지스터와 겹치지 않는다
            for a, r in zip(ins.args, ARG_REGS):
                self.load(r, a)
            self.emit(f"call {sym(ins.sym)}")
            if ins.dst is not None and ins.dst in self.loc:
                self.store(ins.dst, "rax")
        elif op == "print":
            self.load("rsi", ins.args[0])
            self.emit("lea rdi, [rip + .Lfmt]")
            self.emit("xor eax, eax")              # 가변 인자 함수: 벡터 레지스터 인자 0개
            self.emit("call printf@PLT")
        elif op == "ret":
            if ins.args:
                self.load("rax", ins.args[0])
            else:
                self.emit("xor eax, eax")          # main은 0을 돌려준다
            self.emit(f"jmp {self.label('ret')}")
        elif op == "jmp":
            if ins.labels[0] != nxt:
                self.emit(f"jmp {self.label(ins.labels[0])}")
        elif op == "br":
            self.load("rax", ins.args[0])
            self.emit("test rax, rax")
            t, f = ins.labels
            if f == nxt:
                self.emit(f"jne {self.label(t)}")
            elif t == nxt:
                self.emit(f"je {self.label(f)}")
            else:
                self.emit(f"jne {self.label(t)}")
                self.emit(f"jmp {self.label(f)}")
        else:
            raise CodegenError(f"생성할 수 없는 명령 {op}")

    def binop(self, ins):
        a, b = ins.args
        self.load("rax", a)
        self.load("r10", b)
        s = ins.sym
        if s == "+":
            self.emit("add rax, r10")
        elif s == "-":
            self.emit("sub rax, r10")
        elif s == "*":
            self.emit("imul rax, r10")
        elif s in ("/", "%"):
            self.emit("cqo")                       # rax의 부호를 rdx까지 늘린다
            self.emit("idiv r10")                  # 몫은 rax, 나머지는 rdx
            if s == "%":
                self.emit("mov rax, rdx")
        else:
            self.emit("cmp rax, r10")
            self.emit(f"{SETCC[s]} al")
            self.emit("movzx eax, al")             # 32비트 쓰기는 위 32비트를 0으로 채운다
        self.store(ins.dst, "rax")


def gen_program(cfgs, regs=ALLOC_REGS):
    lines = ["    .intel_syntax noprefix", "    .text"]
    for cfg in cfgs:
        lines += FunctionGen(cfg, regs).gen()
        lines.append("")
    lines += ["    .section .rodata", '.Lfmt:', '    .string "%ld\\n"',
              '    .section .note.GNU-stack,"",@progbits']
    return "\n".join(lines) + "\n"
