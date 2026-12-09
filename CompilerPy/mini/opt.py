"""CFG 위의 최적화 패스.

- const_prop: 전역 상수 전파(앞쪽 데이터 흐름 분석) + 상수 접기 + 분기 접기
- copy_prop: 블록 안 복사 전파
- dce: 생존 변수 분석으로 죽은 대입 제거
- simplify_cfg: 빈 블록 건너뛰기, 일직선 블록 합치기, 도달 불가 블록 제거
"""
from .cfg import eval_bin, eval_un
from .dataflow import live_after_each, liveness
from .ir import Instr

NAC = "NAC"   # not a constant: 경로마다 값이 다르거나 실행 중에만 안다


# ---------------- 상수 전파 ----------------
def meet(vals):
    """격자의 만남. 정의 안 됨(None)은 무시하고, 값이 다르면 NAC."""
    out = None
    for v in vals:
        if v is None:
            continue
        if v == NAC or (out is not None and out != v):
            return NAC
        out = v
    return out


def fold(ins, get):
    """명령의 결과가 상수면 그 값을, 아니면 NAC를 돌려준다."""
    vals = [a if isinstance(a, int) else get(a) for a in ins.args]
    if any(v == NAC for v in vals):
        return NAC
    if any(v is None for v in vals):
        return None
    if ins.op == "copy":
        return vals[0]
    if ins.op == "un":
        return eval_un(ins.sym, vals[0])
    if ins.op == "bin":
        if ins.sym in ("/", "%") and vals[1] == 0:
            return NAC          # 0으로 나누기는 실행 시 오류여야 하므로 접지 않는다
        return eval_bin(ins.sym, vals[0], vals[1])
    return NAC


def transfer(block, env):
    env = dict(env)
    for ins in block.instrs:
        if ins.dst is None:
            continue
        if ins.op == "phi":
            env[ins.dst] = NAC if any(a == "undef" for a in ins.args) else meet(
                [a if isinstance(a, int) else env.get(a) for a in ins.args])
        elif ins.op in ("copy", "un", "bin"):
            env[ins.dst] = fold(ins, env.get)
        else:
            env[ins.dst] = NAC                # call 결과
    return env


def const_analysis(cfg):
    out = {l: None for l in cfg.blocks}        # None = 아직 방문 안 함
    entry = cfg.entry.label
    changed = True
    while changed:
        changed = False
        for l, b in cfg.blocks.items():
            if l == entry:
                inn = {p: NAC for p in cfg.params}
            else:
                preds = [out[p.label] for p in b.preds if out[p.label] is not None]
                if not preds:
                    continue
                keys = set().union(*preds)
                inn = {k: meet([p.get(k) for p in preds]) for k in keys}
            new = transfer(b, inn)
            if new != out[l]:
                out[l] = new
                changed = True
    ins_env = {}
    for l, b in cfg.blocks.items():
        if l == entry:
            ins_env[l] = {p: NAC for p in cfg.params}
        else:
            preds = [out[p.label] for p in b.preds if out[p.label] is not None]
            keys = set().union(*preds) if preds else set()
            ins_env[l] = {k: meet([p.get(k) for p in preds]) for k in keys}
    return ins_env


def const_prop(cfg):
    """분석 결과로 상수를 대입하고 계산을 접는다. 바꾼 명령 수를 돌려준다."""
    ins_env = const_analysis(cfg)
    changes = 0
    for l, b in cfg.blocks.items():
        env = dict(ins_env[l])
        for idx, ins in enumerate(b.instrs):
            if ins.op != "phi":
                new_args = []
                for a in ins.args:
                    v = env.get(a) if isinstance(a, str) else None
                    if isinstance(v, int) and not isinstance(v, bool):
                        new_args.append(v)
                        changes += 1
                    else:
                        new_args.append(a)
                ins.args = new_args
            if ins.op in ("un", "bin") and all(isinstance(a, int) for a in ins.args):
                v = fold(ins, env.get)
                if isinstance(v, int):
                    b.instrs[idx] = ins = Instr("copy", ins.dst, [v])
                    changes += 1
            if ins.op == "bin":
                simp = simplify_algebra(ins)
                if simp is not None:
                    b.instrs[idx] = ins = simp
                    changes += 1
            if ins.op == "br" and isinstance(ins.args[0], int):
                target = ins.labels[0] if ins.args[0] else ins.labels[1]
                b.instrs[idx] = Instr("jmp", labels=[target])
                changes += 1
            # 이 명령 뒤의 환경을 갱신
            if ins.dst is not None:
                if ins.op == "phi":
                    env[ins.dst] = transfer_one_phi(ins, env)
                elif ins.op in ("copy", "un", "bin"):
                    env[ins.dst] = fold(ins, env.get)
                else:
                    env[ins.dst] = NAC
    cfg.recompute_edges()
    cfg.remove_unreachable()
    return changes


def transfer_one_phi(ins, env):
    if any(a == "undef" for a in ins.args):
        return NAC
    return meet([a if isinstance(a, int) else env.get(a) for a in ins.args])


def simplify_algebra(ins):
    """x+0, x-0, x*1, 0+x, 1*x → 복사, x*0 → 0. 나머지는 None."""
    a, b = ins.args
    op = ins.sym
    if op in ("+", "-") and b == 0 and isinstance(b, int):
        return Instr("copy", ins.dst, [a])
    if op == "+" and a == 0 and isinstance(a, int):
        return Instr("copy", ins.dst, [b])
    if op == "*" and ((isinstance(b, int) and b == 1) or (isinstance(a, int) and a == 1)):
        return Instr("copy", ins.dst, [a if b == 1 else b])
    if op == "*" and ((isinstance(a, int) and a == 0) or (isinstance(b, int) and b == 0)):
        return Instr("copy", ins.dst, [0])
    return None


# ---------------- 복사 전파 ----------------
def copy_prop(cfg):
    """블록 안에서 x = y 뒤의 x 읽기를 y 읽기로 바꾼다. x나 y가 다시 정의되면 멈춘다."""
    changes = 0
    for b in cfg.blocks.values():
        copies = {}
        for ins in b.instrs:
            if ins.op != "phi":
                new = [copies.get(a, a) if isinstance(a, str) else a for a in ins.args]
                changes += sum(1 for x, y in zip(ins.args, new) if x != y)
                ins.args = new
            if ins.dst is not None:
                copies = {k: v for k, v in copies.items() if k != ins.dst and v != ins.dst}
                if ins.op == "copy" and isinstance(ins.args[0], str) and ins.args[0] != ins.dst:
                    copies[ins.dst] = ins.args[0]
    return changes


# ---------------- 죽은 코드 제거 ----------------
def has_side_effect(ins):
    if ins.op in ("call", "print", "ret", "jmp", "br"):
        return True
    if ins.op == "bin" and ins.sym in ("/", "%"):
        d = ins.args[1]
        return not (isinstance(d, int) and d != 0)   # 0으로 나누기 오류를 없애면 안 된다
    return False


def dce(cfg):
    removed = 0
    while True:
        _, live_out, _ = liveness(cfg)
        round_removed = 0
        for l, b in cfg.blocks.items():
            after = live_after_each(b, live_out[l])
            keep = []
            for ins, live in zip(b.instrs, after):
                if ins.dst is not None and ins.dst not in live and not has_side_effect(ins):
                    round_removed += 1
                    continue
                keep.append(ins)
            b.instrs = keep
        removed += round_removed
        if not round_removed:
            return removed


# ---------------- CFG 정리 ----------------
def simplify_cfg(cfg):
    changes = 0
    # 1) jmp 하나뿐인 블록을 건너뛰게 한다
    while True:
        forward = {l: b.term.labels[0] for l, b in cfg.blocks.items()
                   if len(b.instrs) == 1 and b.term.op == "jmp" and l != cfg.entry.label
                   and b.term.labels[0] != l}
        if not forward:
            break
        has_phi = {l for l, b in cfg.blocks.items() if any(i.op == "phi" for i in b.instrs)}
        did = False
        for b in cfg.blocks.values():
            t = b.term
            if t.op in ("jmp", "br"):
                new = []
                for x in t.labels:
                    y = forward.get(x, x)
                    if y != x and y not in has_phi:
                        did = True
                        changes += 1
                        new.append(y)
                    else:
                        new.append(x)
                t.labels = new
                if t.op == "br" and t.labels[0] == t.labels[1]:
                    b.instrs[-1] = Instr("jmp", labels=[t.labels[0]])
        cfg.recompute_edges()
        cfg.remove_unreachable()
        if not did:
            break
    # 2) 후속이 하나이고 그 후속의 선행도 나 하나면 합친다
    merged = True
    while merged:
        merged = False
        for b in list(cfg.blocks.values()):
            if b.term.op != "jmp":
                continue
            s = b.succs[0]
            if s is b or s is cfg.entry or len(s.preds) != 1 or any(i.op == "phi" for i in s.instrs):
                continue
            b.instrs = b.instrs[:-1] + s.instrs
            del cfg.blocks[s.label]
            for other in cfg.blocks.values():      # s를 선행으로 가리키던 phi를 b로 바꾼다
                for i in other.instrs:
                    if i.op == "phi":
                        i.labels = [b.label if l == s.label else l for l in i.labels]
            cfg.recompute_edges()
            merged = True
            changes += 1
            break
    return changes


def optimize(cfg, log=None):
    """패스를 고정점까지 반복한다. log에 (패스, 바꾼 수)를 남긴다."""
    for _ in range(20):
        total = 0
        for name, p in (("const_prop", const_prop), ("copy_prop", copy_prop),
                        ("dce", dce), ("simplify_cfg", simplify_cfg)):
            n = p(cfg)
            if log is not None and n:
                log.append((name, n))
            total += n
        if total == 0:
            return cfg
    return cfg
