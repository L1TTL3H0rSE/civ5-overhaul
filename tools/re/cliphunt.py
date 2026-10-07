import pickle, bisect, re
ins = pickle.load(open('ins.pkl','rb')); (starts,) = pickle.load(open('starts.pkl','rb'))
def fstart(a): return starts[bisect.bisect_right(starts, a) - 1]
MEM = re.compile(r'dword ptr \[(e[a-ds][xpi])(?: \+ (0x[0-9a-f]+|\d+))?\]')
def scan(win=14):
    res = []
    for i in range(len(ins) - win):
        if ins[i][1] not in ('fld', 'movss', 'mov'): continue
        val = {}; x87 = []; stores = []
        for j in range(i, i + win):
            a, mn, op = ins[j]
            if mn in ('call', 'ret', 'jmp') or mn.startswith('j'): break
            parts = [p.strip() for p in op.split(',')]
            if mn == 'fld':
                m = MEM.fullmatch(parts[0]); x87.append((m.group(1), int(m.group(2) or '0', 0)) if m else None)
            elif mn in ('movss', 'mov') and len(parts) == 2:
                d, s = parts
                ms, md = MEM.fullmatch(s), MEM.fullmatch(d)
                if ms and not md: val[d] = (ms.group(1), int(ms.group(2) or '0', 0))
                elif md and not ms: stores.append((md.group(1), int(md.group(2) or '0', 0), val.get(s), a))
            elif mn == 'fstp':
                md = MEM.fullmatch(parts[0])
                src = x87.pop() if x87 else None
                if md: stores.append((md.group(1), int(md.group(2) or '0', 0), src, a))
        # signature: dst X..X+0xc receive src offsets 0,8,4,0xc from one base reg
        by = {}
        at = {}
        for dreg, doff, src, sa in stores:
            if src: by.setdefault(dreg, {})[doff] = src; at[(dreg, doff)] = sa
        for dreg, m in by.items():
            for X in m:
                q = [m.get(X + k) for k in (0, 4, 8, 0xc)]
                if all(q) and len({s[0] for s in q}) == 1 and [s[1] for s in q] == [0, 8, 4, 0xc]:
                    res.append((fstart(ins[i][0]), at[(dreg, X + 0xc)], dreg, X, q[0][0]))
    out, seen = [], set()
    for r in res:
        if r[1] not in seen:
            seen.add(r[1]); out.append(r)
    return out
if __name__ == '__main__':
    for f, a, dreg, X, sreg in scan(): print(hex(f), hex(a), f'[{sreg}] -> [{dreg}+{X:#x}]')
