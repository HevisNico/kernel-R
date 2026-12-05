import itertools, random, sys
from net import make_net
from net2 import explore2, condC2
from net3 import diamond
rng=random.Random(7); k=0
for _ in range(3000):
    n_ext=rng.choice([2,3]); cells=make_net(rng,n_ext,rng.choice([1,2,3,4]))
    alls=[frozenset(s) for r in range(1,n_ext+1) for s in itertools.combinations(range(n_ext),r)]
    les=rng.sample(alls,rng.randint(2,len(alls)))
    r=explore2(cells,les)
    if r is None: continue
    F,P,W,Q=r; cs=range(len(cells))
    if len(F)!=1 or not any(A&B for c in cs for A,B in itertools.combinations(P[c],2)): continue
    if all(condC2(W[c],Q[c]) for c in cs) or diamond(cells,les): continue
    bad=[c for c in cs if not condC2(W[c],Q[c])]
    print("cells",cells,"lessons",[sorted(l) for l in les])
    for c in bad: print("   cell",c,"theta",cells[c][1],"W",sorted(map(sorted,W[c])),"Q",sorted(map(sorted,Q[c])))
    k+=1
    if k>=6: break
