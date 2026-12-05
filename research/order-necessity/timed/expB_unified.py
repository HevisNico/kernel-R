"""Experiment B (unified law): curriculum = set of TIMED lessons (line set + arrival times; the same line set may
appear with several timings). All fair orders, BFS to finals (states where no lesson writes), as in
research/order-necessity/closure.py. Competition = distinct intersecting episode sets at a cell over reachable states.
Checks: >1 final => competition; no competition => final = formula min(C, ceil(theta/|S|)).
Usage: python3 -B expB_unified.py SEED NNETS"""
import itertools, math, random, sys
from collections import Counter, deque
from tmodel import net_read, competes
from expA_retime import make_net, G

def explore(net, lessons, C=4, limit=60000):
    n = sum(len(p) for p, _ in net); s0 = tuple([0] * n)
    seen = {s0}; q = deque([s0]); finals = set(); rec = {}
    while q:
        g = q.popleft(); frozen = True
        for L in lessons:
            h, _, wrote = net_read(net, g, L, C, record=rec)
            if wrote:
                frozen = False
                if h not in seen:
                    seen.add(h); q.append(h)
                    if len(seen) > limit: return None, None
        if frozen: finals.add(g)
    return finals, rec

def formula(net, rec, C=4):
    out = []
    for c, (ports, theta) in enumerate(net):
        for k in range(len(ports)):
            S = [S for S in rec.get(c, ()) if k in S]
            out.append(min(C, math.ceil(theta / len(S[0]))) if S else 0)
    return tuple(out)

if __name__ == "__main__":
    seed = int(sys.argv[1]); N = int(sys.argv[2]); rng = random.Random(seed)
    tab = Counter(); fok = Counter(); bad = []
    for trial in range(N):
        n_ext = rng.choice([2, 3]); net = make_net(rng, n_ext, rng.choice([1, 2, 3]))
        alls = [tuple(s) for r in range(1, n_ext + 1) for s in itertools.combinations(range(n_ext), r)]
        k = rng.choice([2, 3])
        lessons = []
        for _ in range(k):
            L = rng.choice(alls); lessons.append({x: rng.choice(G) for x in L})
        F, rec = explore(net, lessons)
        if F is None: continue
        comp = competes(rec); tab[(comp, len(F) > 1)] += 1
        if not comp:
            ok = F == {formula(net, rec)}; fok[ok] += 1
            if not ok: bad.append((net, lessons, F))
    print("seed", seed)
    print("(timed competition, order of timed lessons changes final):", dict(tab))
    print("competition-free cases matching the formula:", dict(fok))
    for b in bad[:3]: print(b)
