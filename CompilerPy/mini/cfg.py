"""기본 블록(basic block)과 제어 흐름 그래프(CFG), 그리고 CFG를 직접 실행하는 IR 실행기.

기본 블록: 처음으로만 들어오고 끝에서만 나가는 명령 묶음. 마지막 명령은 jmp/br/ret이다.
"""
from collections import OrderedDict

from .errors import MiniRuntimeError, div_trunc, mod_trunc, wrap64
from .ir import Instr

# 사라진 간선의 phi 항목을 지울지. 22편에서 끄고 버그를 재현하려고 둔 스위치다.
PRUNE_STALE_PHI = True


class Block:
    def __init__(self, label):
        self.label = label
        self.instrs = []        # 마지막이 종결 명령
        self.preds = []
        self.succs = []

    @property
    def term(self):
        return self.instrs[-1]


class CFG:
    def __init__(self, name, params, blocks):
        self.name = name
        self.params = params
        self.blocks = blocks    # OrderedDict: label -> Block, 첫 블록이 entry

    @property
    def entry(self):
        return next(iter(self.blocks.values()))

    def recompute_edges(self):
        for b in self.blocks.values():
            b.preds, b.succs = [], []
        for b in self.blocks.values():
            t = b.term
            targets = t.labels if t.op in ("jmp", "br") else []
            for l in dict.fromkeys(targets):     # br a ? L : L 처럼 같은 곳이면 한 번만
                b.succs.append(self.blocks[l])
                self.blocks[l].preds.append(b)
        # 분기를 접어 간선이 사라지면, 그 간선으로 들어오던 phi 항목도 지운다.
        # 남겨 두면 블록을 합칠 때 같은 라벨 항목이 둘이 되어 엉뚱한 값을 고른다(22편).
        for b in self.blocks.values() if PRUNE_STALE_PHI else []:
            preds = {p.label for p in b.preds}
            for i in b.instrs:
                if i.op == "phi":
                    keep = [(l, a) for l, a in zip(i.labels, i.args) if l in preds]
                    i.labels = [l for l, _ in keep]
                    i.args = [a for _, a in keep]

    def remove_unreachable(self):
        seen, stack = set(), [self.entry]
        while stack:
            b = stack.pop()
            if b.label in seen:
                continue
            seen.add(b.label)
            stack.extend(s for s in b.succs)
        removed = [l for l in self.blocks if l not in seen]
        for l in removed:
            del self.blocks[l]
        for b in self.blocks.values():           # 지워진 선행 블록을 가리키는 phi 항목도 지운다
            for i in b.instrs:
                if i.op == "phi":
                    keep = [(l, a) for l, a in zip(i.labels, i.args) if l in seen]
                    i.labels = [l for l, _ in keep]
                    i.args = [a for _, a in keep]
        self.recompute_edges()
        return removed

    def instr_count(self):
        return sum(len(b.instrs) for b in self.blocks.values())


def build_cfg(fn):
    """선형 IR을 블록으로 자른다. 리더(leader): 첫 명령, label, 종결 명령 바로 다음."""
    blocks = OrderedDict()
    cur = Block("entry")
    blocks["entry"] = cur
    for ins in fn.instrs:
        if ins.op == "label":
            name = ins.labels[0]
            if cur is not None and (not cur.instrs or not cur.instrs[-1].is_terminator()):
                cur.instrs.append(Instr("jmp", labels=[name]))     # 아래로 흘러가는 길을 명시한다
            cur = Block(name)
            blocks[name] = cur
            continue
        if cur is None or (cur.instrs and cur.instrs[-1].is_terminator()):
            # 종결 명령 뒤에 label 없이 온 명령: 도달할 수 없으므로 버린다
            continue
        cur.instrs.append(ins)
    for b in blocks.values():
        if not b.instrs or not b.term.is_terminator():
            b.instrs.append(Instr("ret", args=[0] if fn.name != "main" else []))
    cfg = CFG(fn.name, fn.params, blocks)
    cfg.recompute_edges()
    cfg.remove_unreachable()
    return cfg


def dump_cfg(cfg, show_edges=True):
    out = [f"function {cfg.name}({', '.join(cfg.params)})"]
    for b in cfg.blocks.values():
        head = f"{b.label}:"
        if show_edges and b.preds:
            head += f"    ; preds: {', '.join(p.label for p in b.preds)}"
        out.append(head)
        out += ["    " + str(i) for i in b.instrs]
    return "\n".join(out)


# ---- IR 실행기 ----
def eval_bin(op, a, b):
    if op == "+":
        return wrap64(a + b)
    if op == "-":
        return wrap64(a - b)
    if op == "*":
        return wrap64(a * b)
    if op == "/":
        return div_trunc(a, b)
    if op == "%":
        return mod_trunc(a, b)
    return int({"==": a == b, "!=": a != b, "<": a < b,
                "<=": a <= b, ">": a > b, ">=": a >= b}[op])


def eval_un(op, a):
    return wrap64(-a) if op == "-" else 1 - a


class IRMachine:
    """CFG 목록을 그대로 실행한다. 최적화 전후 결과를 비교하는 데 쓴다."""

    def __init__(self, cfgs):
        self.cfgs = {c.name: c for c in cfgs}
        self.out = []
        self.executed = 0
        self.depth = 0

    def run(self):
        self.call("main", [])
        return self.out

    def call(self, name, args):
        if self.depth >= 500:
            raise MiniRuntimeError("호출 깊이 한도를 넘었다")
        cfg = self.cfgs[name]
        env = dict(zip(cfg.params, args))
        b, prev = cfg.entry, None
        self.depth += 1
        try:
            while True:
                # phi는 블록 맨 앞에 모여 있고 동시에 읽힌다고 본다
                phis = [i for i in b.instrs if i.op == "phi"]
                vals = [self.value(env, i.args[i.labels.index(prev.label)]) for i in phis]
                for i, v in zip(phis, vals):
                    env[i.dst] = v
                for ins in b.instrs[len(phis):]:
                    self.executed += 1
                    op = ins.op
                    if op == "copy":
                        env[ins.dst] = self.value(env, ins.args[0])
                    elif op == "bin":
                        env[ins.dst] = eval_bin(ins.sym, self.value(env, ins.args[0]),
                                                self.value(env, ins.args[1]))
                    elif op == "un":
                        env[ins.dst] = eval_un(ins.sym, self.value(env, ins.args[0]))
                    elif op == "call":
                        r = self.call(ins.sym, [self.value(env, a) for a in ins.args])
                        if ins.dst is not None:
                            env[ins.dst] = r
                    elif op == "print":
                        self.out.append(str(self.value(env, ins.args[0])))
                    elif op == "ret":
                        return self.value(env, ins.args[0]) if ins.args else 0
                    elif op == "jmp":
                        b, prev = cfg.blocks[ins.labels[0]], b
                        break
                    elif op == "br":
                        target = ins.labels[0] if self.value(env, ins.args[0]) else ins.labels[1]
                        b, prev = cfg.blocks[target], b
                        break
                    else:
                        raise MiniRuntimeError(f"실행할 수 없는 명령 {op}")
        finally:
            self.depth -= 1

    @staticmethod
    def value(env, a):
        if isinstance(a, int):
            return a
        if a == "undef":
            return 0
        if a not in env:
            raise MiniRuntimeError(f"값이 없는 변수 {a}를 읽었다")
        return env[a]
