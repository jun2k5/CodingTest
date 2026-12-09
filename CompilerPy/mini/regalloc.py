"""선형 스캔 레지스터 할당(Poletto·Sarkar 1999).

1) 블록을 한 줄로 늘어놓고 명령에 번호를 붙인다.
2) 생존 변수 분석으로 변수마다 생존 구간 [시작, 끝]을 구한다(구멍은 무시하고 한 구간으로 본다).
3) 시작 순서로 훑으며 레지스터를 준다. 모자라면 끝이 가장 먼 구간을 스택으로 보낸다(spill).
"""
from .dataflow import liveness


def number(cfg):
    """(블록 라벨 -> (첫 번호, 끝 번호), 번호 순 명령 목록)."""
    ranges, flat = {}, []
    pos = 0
    for l, b in cfg.blocks.items():
        start = pos
        for ins in b.instrs:
            flat.append((pos, ins))
            pos += 2                # 짝수 번호: 사이에 나중에 명령을 끼울 여유
        ranges[l] = (start, pos - 2)
    return ranges, flat


def intervals(cfg):
    live_in, live_out, _ = liveness(cfg)
    ranges, flat = number(cfg)
    iv = {}

    def touch(v, p):
        s, e = iv.get(v, (p, p))
        iv[v] = (min(s, p), max(e, p))

    for p in cfg.params:
        touch(p, -1)                         # 함수 입구에서 이미 값이 있다
    for p, ins in flat:
        for u in ins.uses():
            touch(u, p)
        if ins.dst is not None:
            touch(ins.dst, p)
    for l, (s, e) in ranges.items():
        for v in live_in[l]:
            touch(v, s)
        for v in live_out[l]:
            touch(v, e)
    return iv


def linear_scan(iv, regs):
    """iv: 변수 -> (시작, 끝). 변수 -> ('reg', 이름) 또는 ('stack', 번호)."""
    loc = {}
    free = list(regs)
    active = []                  # (끝, 변수), 끝 순 정렬
    nstack = 0
    for v, (start, end) in sorted(iv.items(), key=lambda kv: (kv[1][0], kv[0])):
        # 끝난 구간의 레지스터를 돌려받는다
        still = []
        for e, a in active:
            if e < start:
                free.append(loc[a][1])
            else:
                still.append((e, a))
        active = still
        if free:
            free.sort(key=regs.index)
            loc[v] = ("reg", free.pop(0))
            active.append((end, v))
        else:
            far_end, far = active[-1]
            if far_end > end:
                # 더 오래 사는 쪽을 스택으로 보내고 그 레지스터를 가져온다
                loc[v] = loc[far]
                loc[far] = ("stack", nstack)
                active.pop()
                active.append((end, v))
            else:
                loc[v] = ("stack", nstack)
            nstack += 1
        active.sort()
    return loc, nstack


def allocate(cfg, regs):
    iv = intervals(cfg)
    loc, nstack = linear_scan(iv, regs)
    return loc, nstack, iv
