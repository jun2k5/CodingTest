"""데이터 흐름 분석: 생존 변수(liveness).

변수 v가 지점 p에서 살아 있다 = p에서 출발해 v를 다시 쓰기(def) 전에 읽는(use) 경로가 있다.
뒤쪽 방향 분석이다.
  live_out[B] = ∪ live_in[S]   (S는 B의 후속 블록)
  live_in[B]  = use[B] ∪ (live_out[B] - def[B])
변화가 없을 때까지 반복한다(고정점).
"""


def use_def(block):
    """use: 블록 안에서 정의되기 전에 읽히는 변수. def: 블록 안에서 정의되는 변수."""
    use, defs = set(), set()
    for ins in block.instrs:
        if ins.op == "phi":
            # phi의 피연산자는 선행 블록 끝에서 읽힌다고 본다. 아래 phi_uses가 따로 처리한다.
            defs.add(ins.dst)
            continue
        for u in ins.uses():
            if u not in defs:
                use.add(u)
        if ins.dst is not None:
            defs.add(ins.dst)
    return use, defs


def phi_uses(cfg):
    """(선행 블록 라벨) -> 그 블록 끝에서 phi 때문에 살아 있어야 하는 변수들."""
    out = {l: set() for l in cfg.blocks}
    for b in cfg.blocks.values():
        for ins in b.instrs:
            if ins.op == "phi":
                for l, a in zip(ins.labels, ins.args):
                    if isinstance(a, str) and a != "undef":
                        out[l].add(a)
    return out


def liveness(cfg):
    ud = {l: use_def(b) for l, b in cfg.blocks.items()}
    pu = phi_uses(cfg)
    live_in = {l: set() for l in cfg.blocks}
    live_out = {l: set() for l in cfg.blocks}
    rounds = 0
    changed = True
    order = list(reversed(list(cfg.blocks)))     # 뒤쪽 분석은 역순으로 돌면 빨리 수렴한다
    while changed:
        changed = False
        rounds += 1
        for l in order:
            b = cfg.blocks[l]
            out = set(pu[l])
            for s in b.succs:
                phi_defs = {i.dst for i in s.instrs if i.op == "phi"}
                out |= live_in[s.label] - phi_defs
            use, defs = ud[l]
            inn = use | (out - defs)
            if out != live_out[l] or inn != live_in[l]:
                live_out[l], live_in[l] = out, inn
                changed = True
    return live_in, live_out, rounds


def live_after_each(block, live_out):
    """블록 안 명령마다, 그 명령 바로 뒤에 살아 있는 변수 집합 목록."""
    live = set(live_out)
    after = []
    for ins in reversed(block.instrs):
        after.append(set(live))
        if ins.dst is not None:
            live.discard(ins.dst)
        if ins.op != "phi":
            live |= set(ins.uses())
    after.reverse()
    return after
