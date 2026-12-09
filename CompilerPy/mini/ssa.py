"""SSA(정적 단일 대입) 변환과 되돌리기.

1) 지배자: Cooper·Harvey·Kennedy의 반복 알고리즘("A Simple, Fast Dominance Algorithm")으로 직속 지배자(idom)를 구한다.
2) 지배 경계(dominance frontier): 같은 논문의 방법으로 구한다.
3) phi 배치: 변수를 정의하는 블록들의 반복 지배 경계에 phi를 둔다(Cytron 외 1991).
   그 블록 입구에서 변수가 살아 있을 때만 둔다(pruned SSA).
4) 이름 바꾸기: 지배자 트리를 내려가며 정의마다 새 번호를 붙인다.
5) 되돌리기: 임계 간선을 쪼갠 뒤 phi를 선행 블록 끝의 복사로 바꾼다.
"""
from .dataflow import liveness
from .ir import Instr
from .cfg import Block


def reverse_postorder(cfg):
    seen, order = set(), []

    def dfs(b):
        seen.add(b.label)
        for s in b.succs:
            if s.label not in seen:
                dfs(s)
        order.append(b)

    dfs(cfg.entry)
    return list(reversed(order))


def dominators(cfg):
    """label -> 직속 지배자 label. entry의 idom은 자기 자신."""
    rpo = reverse_postorder(cfg)
    index = {b.label: i for i, b in enumerate(rpo)}
    entry = cfg.entry.label
    idom = {entry: entry}

    def intersect(a, b):
        while a != b:
            while index[a] > index[b]:
                a = idom[a]
            while index[b] > index[a]:
                b = idom[b]
        return a

    changed = True
    while changed:
        changed = False
        for b in rpo[1:]:
            preds = [p.label for p in b.preds if p.label in idom]
            new = preds[0]
            for p in preds[1:]:
                new = intersect(p, new)
            if idom.get(b.label) != new:
                idom[b.label] = new
                changed = True
    return idom


def dominance_frontiers(cfg, idom):
    df = {l: set() for l in cfg.blocks}
    for b in cfg.blocks.values():
        if len(b.preds) >= 2:
            for p in b.preds:
                runner = p.label
                while runner != idom[b.label]:
                    df[runner].add(b.label)
                    runner = idom[runner]
    return df


def dom_tree(idom):
    children = {l: [] for l in idom}
    for l, d in idom.items():
        if l != d:
            children[d].append(l)
    return children


def to_ssa(cfg):
    """cfg를 제자리에서 SSA로 바꾼다. 놓은 phi 수를 돌려준다."""
    idom = dominators(cfg)
    df = dominance_frontiers(cfg, idom)
    live_in, _, _ = liveness(cfg)

    defsites = {}
    for b in cfg.blocks.values():
        for ins in b.instrs:
            if ins.dst is not None:
                defsites.setdefault(ins.dst, set()).add(b.label)
    for p in cfg.params:
        defsites.setdefault(p, set()).add(cfg.entry.label)

    nphi = 0
    for v, sites in defsites.items():
        work = list(sites)
        placed = set()
        while work:
            x = work.pop()
            for y in df[x]:
                if y in placed or v not in live_in[y]:
                    continue
                blk = cfg.blocks[y]
                blk.instrs.insert(0, Instr("phi", v, [v] * len(blk.preds),
                                           labels=[p.label for p in blk.preds]))
                placed.add(y)
                nphi += 1
                if y not in sites:
                    work.append(y)

    counter = {}
    stacks = {}

    def new_name(v):
        counter[v] = counter.get(v, 0) + 1
        name = f"{v}_{counter[v]}"
        stacks.setdefault(v, []).append(name)
        return name

    def top(v):
        st = stacks.get(v)
        return st[-1] if st else "undef"

    # 매개변수는 entry에서 정의된 것으로 본다. 이름은 그대로 두고 스택에만 넣는다.
    for p in cfg.params:
        stacks[p] = [p]

    children = dom_tree(idom)

    def rename(label):
        b = cfg.blocks[label]
        pushed = []
        for ins in b.instrs:
            if ins.op != "phi":
                ins.args = [top(a) if isinstance(a, str) else a for a in ins.args]
            if ins.dst is not None:
                orig = ins.dst
                ins.dst = new_name(orig)
                pushed.append(orig)
        for s in b.succs:
            for ins in s.instrs:
                if ins.op != "phi":
                    break
                k = ins.labels.index(label)
                ins.args[k] = top(ins.args[k])
        for c in children[label]:
            rename(c)
        for v in pushed:
            stacks[v].pop()

    # phi의 피연산자는 원래 이름을 갖고 있어야 rename에서 찾을 수 있다
    rename(cfg.entry.label)
    return nphi


def from_ssa(cfg):
    """phi를 복사로 바꿔 SSA를 벗어난다. 추가한 블록 수(임계 간선 쪼개기)를 돌려준다."""
    split = 0
    for b in list(cfg.blocks.values()):
        phis = [i for i in b.instrs if i.op == "phi"]
        if not phis:
            continue
        for p in list(b.preds):
            pred = p
            if len(p.succs) > 1:
                # 임계 간선: 선행 블록이 여러 곳으로 가고 b도 여러 곳에서 온다. 중간 블록을 끼운다.
                mid = Block(f"{p.label}_to_{b.label}")
                mid.instrs = [Instr("jmp", labels=[b.label])]
                cfg.blocks[mid.label] = mid
                p.term.labels = [mid.label if l == b.label else l for l in p.term.labels]
                for i in phis:
                    i.labels = [mid.label if l == p.label else l for l in i.labels]
                pred = mid
                split += 1
            # 병렬 복사를 안전하게: 먼저 모두 임시로 옮긴 뒤 목적지에 넣는다
            moves = [(i.dst, i.args[i.labels.index(pred.label)]) for i in phis]
            temps = [(f"{d}_in_{pred.label}", s) for d, s in moves]
            copies = [Instr("copy", t, [s]) for t, s in temps if s != "undef"]
            copies += [Instr("copy", d, [t]) for (d, s), (t, _) in zip(moves, temps) if s != "undef"]
            pred.instrs[-1:-1] = copies
        b.instrs = [i for i in b.instrs if i.op != "phi"]
    cfg.recompute_edges()
    return split
