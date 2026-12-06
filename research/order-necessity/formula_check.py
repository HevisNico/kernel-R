"""Check of the theorem's formula: with no competition, every port of a pulsed set S at a cell ends at
min(C, ceil(theta/|S|)) if S is ever pulsed, else 0, in every final; and the final is unique."""
import itertools, math, random, sys
from collections import Counter
exec(open('order_law.py').read().split("rng = random.Random")[0])
rng = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 3)
res = Counter()
for trial in range(4000):
    n_ext = rng.choice([2, 3]); cells = make_net(rng, n_ext, rng.choice([1, 2, 3]))
    alls = [frozenset(s) for r in range(1, n_ext + 1) for s in itertools.combinations(range(n_ext), r)]
    cur = rng.sample(alls, rng.randint(1, len(alls)))
    C = 4
    F, P = explore(cells, cur, C=C)
    if F is None or competes(P):
        continue
    offs = []; idx = 0
    for ports, _ in cells: offs.append(idx); idx += len(ports)
    pred = [0] * idx
    for c, items in P.items():
        theta = cells[c][1]
        for S, L in items:
            for k in S:
                pred[offs[c] + k] = min(C, math.ceil(theta / len(S)))
    res[("unique" if len(F) == 1 else "NOT unique", "formula ok" if F == {tuple(pred)} else "formula WRONG")] += 1
print(dict(res))
