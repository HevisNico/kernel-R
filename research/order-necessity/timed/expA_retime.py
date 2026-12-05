"""Experiment A: fixed lesson sequence, every retiming of arrivals within reads.
Arrival-order memory = two retimings give different final gains (or different per-read trajectories).
Usage: python3 -B expA_retime.py SEED NNETS"""
import itertools, random, sys
from collections import Counter
from tmodel import net_read, competes

G = [0.0, 0.6, 2.0]
def make_net(rng, n_ext, n_cells, max_in=3):
    net = []
    for c in range(n_cells):
        srcs = [("x", i) for i in range(n_ext)] + [("c", j) for j in range(c)]
        k = rng.randint(1, min(max_in, len(srcs)))
        ports = [(kind, i, 0.0 if kind == "x" else rng.choice([0.5, 1.0, 2.0])) for kind, i in rng.sample(srcs, k)]
        net.append((ports, rng.choice([0.5, 1.5, 2.5, 3.5])))
    return net

def run(net, seq, timing):
    n = sum(len(p) for p, _ in net); g = tuple([0] * n); rec = {}; traj = []
    for r, L in enumerate(seq):
        rr = {}
        g, fires, _ = net_read(net, g, timing(r, L), record=rr)
        for c, S in rr.items():
            rec.setdefault(c, set()).update(S); rec.setdefault(("u", c), set()).add(frozenset().union(*S))
        traj.append((g, tuple(f is not None for f in fires)))
    return g, tuple(traj), rec

if __name__ == "__main__":
    seed = int(sys.argv[1]); N = int(sys.argv[2]); rng = random.Random(seed)
    tab = Counter(); tabU = Counter(); tabT = Counter(); ex = []
    for trial in range(N):
        n_ext = rng.choice([2, 3]); net = make_net(rng, n_ext, rng.choice([1, 2, 3]))
        alls = [tuple(s) for r in range(1, n_ext + 1) for s in itertools.combinations(range(n_ext), r)]
        cur = rng.sample(alls, rng.choice([1, 2])) if len(alls) > 1 else alls
        nreads = 8
        seq = [cur[r % len(cur)] for r in range(nreads)] if rng.random() < 0.5 else [rng.choice(cur) for _ in range(nreads)]
        slots = [(li, x) for li, L in enumerate(cur) for x in L]
        finals = set(); trajs = set(); rec = {}
        # all per-lesson timings
        for combo in itertools.product(G, repeat=len(slots)):
            tm = {s: t for s, t in zip(slots, combo)}
            f, tr, rc = run(net, seq, lambda r, L: {x: tm[(cur.index(L), x)] for x in L})
            finals.add(f); trajs.add(tr)
            for c, S in rc.items(): rec.setdefault(c, set()).update(S)
        # random per-read timings
        for _ in range(60):
            tms = [{x: rng.choice(G) for x in L} for L in seq]
            f, tr, rc = run(net, seq, lambda r, L: tms[r])
            finals.add(f); trajs.add(tr)
            for c, S in rc.items(): rec.setdefault(c, set()).update(S)
        comp = competes({c: S for c, S in rec.items() if not isinstance(c, tuple)})
        ucomp = competes({c: S for c, S in rec.items() if isinstance(c, tuple)})
        tabU[(ucomp, comp, len(finals) > 1)] += 1
        tab[(comp, len(finals) > 1)] += 1; tabT[(comp, len(trajs) > 1)] += 1
        if not comp and len(trajs) > 1: ex.append((net, cur, seq))
    print("seed", seed, "networks", N)
    print("FINAL  (timed competition, retiming changes final):", dict(tab))
    print("TRAJ   (timed competition, retiming changes trajectory):", dict(tabT))
    print("(untimed read-level competition, timed competition, final memory):", dict(tabU))
    print("counterexamples (no competition but memory):", len(ex))
    for e in ex[:3]: print(e)
