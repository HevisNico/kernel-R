"""Test (scratch, development): order matters iff lessons compete at a cell (pulsed port sets S != T with S & T != empty,
seen during learning, transients included). Uses closure.py's network model."""
import itertools, random, sys
from collections import deque, Counter
from closure import make_net, step

def explore(cells, lessons, C=4, limit=100000):
    n = sum(len(p) for p, _ in cells)
    start = tuple([0]*n); seen = {start}; q = deque([start]); finals = set(); pulsed = {}
    offs=[]; idx=0
    for ports,_ in cells: offs.append(idx); idx+=len(ports)
    while q:
        g = q.popleft(); frozen = True
        for L in lessons:
            # record pulsed subsets per cell under this state
            fired=[]
            for c,(ports,theta) in enumerate(cells):
                pul=frozenset(k for k,(t,i) in enumerate(ports) if (t=="x" and i in L) or (t=="c" and fired[i]))
                if pul: pulsed.setdefault(c,set()).add((pul, L))
                s=sum(g[offs[c]+k] for k in pul)
                fired.append(1 if (pul and s>=theta) else 0)
            h, wrote, _ = step(cells, g, L, C)
            if wrote:
                frozen=False
                if h not in seen:
                    seen.add(h); q.append(h)
                    if len(seen)>limit: return None, None
        if frozen: finals.add(g)
    return finals, pulsed

def competes(pulsed):
    for c, items in pulsed.items():
        subsets = {}
        for S, L in items: subsets.setdefault(S, set()).add(L)
        for (S, Ls), (T, Lt) in itertools.combinations(subsets.items(), 2):
            if S & T:          # nested or partial overlap, S != T
                return True
    return False

rng = random.Random(int(sys.argv[1]) if len(sys.argv)>1 else 7)
pair = Counter(); multi = Counter(); ex = []
for trial in range(1500):
    n_ext = rng.choice([2,3]); cells = make_net(rng, n_ext, rng.choice([1,2,3]))
    alls = [frozenset(s) for r in range(1,n_ext+1) for s in itertools.combinations(range(n_ext), r)]
    # pairs
    L1, L2 = rng.sample(alls, 2)
    F, P = explore(cells, [L1, L2])
    if F is None: continue
    dep = len(F) > 1; comp = competes(P)
    pair[(comp, dep)] += 1
    if comp != dep and len(ex) < 6: ex.append(("pair", cells, [sorted(L1), sorted(L2)], len(F)))
    # whole curricula
    cur = rng.sample(alls, rng.randint(2, len(alls)))
    F, P = explore(cells, cur)
    if F is None: continue
    multi[(competes(P), len(F) > 1)] += 1
print("PAIRS (competes, order-dependent):", dict(pair))
print("CURRICULA (competes, >1 final):", dict(multi))
for e in ex: print(e)
