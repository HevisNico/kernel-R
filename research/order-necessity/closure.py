"""Exploration (scratch): monotone threshold closures where success inhibits learning.
Cells in a DAG; ports = incoming lines (external or cell outputs); integer gains from 0; threshold theta (half-integer).
Lesson = set of active external lines; propagate in topological order; cell fires iff sum of pulsed gains >= theta;
silent with pulses -> each pulsed port +1 (cap C). Final states = states where no lesson writes. Reachable over all orders."""
import itertools, random, sys
from collections import deque

def make_net(rng, n_ext, n_cells, max_in=3):
    cells = []
    for c in range(n_cells):
        srcs = [("x", i) for i in range(n_ext)] + [("c", j) for j in range(c)]
        k = rng.randint(1, min(max_in, len(srcs)))
        ports = rng.sample(srcs, k)
        theta = rng.choice([0.5, 1.5, 2.5])
        cells.append((ports, theta))
    return cells

def step(cells, g, lesson, C=4):
    g = list(g); fired = []; wrote = False; idx = 0; offs = []
    for ports, theta in cells:
        offs.append(idx); idx += len(ports)
    for c, (ports, theta) in enumerate(cells):
        o = offs[c]
        pul = [k for k, (t, i) in enumerate(ports) if (t == "x" and i in lesson) or (t == "c" and fired[i])]
        if not pul:
            fired.append(0); continue
        s = sum(g[o + k] for k in pul)
        if s >= theta:
            fired.append(1)
        else:
            fired.append(0)
            for k in pul:
                if g[o + k] < C:
                    g[o + k] += 1; wrote = True
    return tuple(g), wrote, tuple(fired)

def reachable_finals(cells, lessons, C=4, limit=200000):
    n = sum(len(p) for p, _ in cells)
    start = tuple([0] * n)
    seen = {start}; q = deque([start]); finals = set()
    while q:
        s = q.popleft()
        frozen = True
        for L in lessons:
            t, wrote, _ = step(cells, s, L, C)
            if wrote:
                frozen = False
                if t not in seen:
                    seen.add(t); q.append(t)
                    if len(seen) > limit: return None, len(seen)
        if frozen: finals.add(s)
    return finals, len(seen)

def function(cells, g, lessons):
    return tuple(step(cells, g, L)[2][-1] for L in lessons)

if __name__ == "__main__":
    rng = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
    stats = []
    for trial in range(300):
        n_ext = rng.choice([2, 3]); n_cells = rng.choice([2, 3, 4])
        cells = make_net(rng, n_ext, n_cells)
        alls = [frozenset(s) for r in range(1, n_ext + 1) for s in itertools.combinations(range(n_ext), r)]
        lessons = rng.sample(alls, rng.randint(1, len(alls)))
        F, nseen = reachable_finals(cells, lessons)
        if F is None: continue
        funcs = {function(cells, f, lessons) for f in F}
        stats.append((len(F), len(funcs), cells, lessons, F))
    from collections import Counter
    print("trials", len(stats))
    print("|finals| distribution", Counter(s[0] for s in stats).most_common(12))
    print("distinct functions among finals", Counter(s[1] for s in stats).most_common())
    # antichain test: are finals pairwise incomparable in product order?
    anti = 0; comp = 0
    for nF, nf, cells, lessons, F in stats:
        F = list(F)
        ok = all(not (all(a <= b for a, b in zip(x, y)) or all(b <= a for a, b in zip(x, y))) for x, y in itertools.combinations(F, 2))
        anti += ok; comp += (not ok)
    print("finals form antichain:", anti, " have comparable pair:", comp)
    import pickle; pickle.dump(stats, open("/tmp/claude-0/s/789434347176/scratchpad/sil/stats.pkl", "wb"))
