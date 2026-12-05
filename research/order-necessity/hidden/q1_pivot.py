import sys, random
sys.path.insert(0,'.'); from lib import *; from static import *
from collections import Counter
seed=int(sys.argv[1]); N=int(sys.argv[2]); C=4
rng=random.Random(seed); cnt=Counter(); bad=[]; miss=None
def forced(cells,g,L,c0,val):
    offs=offs_of(cells); fired=[]
    for c,(ports,theta) in enumerate(cells):
        pul=[k for k,(t,i) in enumerate(ports) if (t=="x" and i in L) or (t=="c" and fired[i])]
        if c==c0: fired.append(val if pul else 0); continue
        fired.append(1 if pul and sum(g[offs[c]+k] for k in pul)>=theta else 0)
    return fired[-1]
for trial in range(N):
    n_ext,cells=gen(rng,n_ext=rng.choice([2,3,4]),n_cells=rng.choice([2,3,4]))
    alls=subsets(n_ext); K=rng.sample(alls,rng.randint(1,len(alls)))
    F,seen=explore(cells,K,C)
    if F is None or len(F)==1: continue
    F=sorted(F); n=len(F[0]); cellof=[c for c,(ps,_) in enumerate(cells) for _ in ps]
    var={cellof[p] for p in range(n) if len({f[p] for f in F})>1}
    lo=[min(f[p] for f in F) for p in range(n)]; hi=[max(f[p] for f in F) for p in range(n)]; fs=firing_sets(cells,K,C)
    for L in alls:
        if L in K: continue
        beh={fire(cells,f,L,C) for f in F}
        if None in three_valued(cells,L,lo,hi,C,fs) and len(beh)==1:
            sz=(len(cells),n)
            if miss is None or sz<miss[0]: miss=(sz,cells,K,L,F)
        if len(var)!=1: continue
        c0=next(iter(var)); cnt['probes, one varying cell']+=1
        crev=len({b[c0] for b in beh})>1; orev=len({b[-1] for b in beh})>1
        piv=forced(cells,F[0],L,c0,0)!=forced(cells,F[0],L,c0,1)
        pred=crev and (piv or c0==len(cells)-1)
        cnt[('output reveals',orev,'pred',pred)]+=1
        if orev!=pred: bad.append((cells,K,L))
print(seed,dict(cnt),'violations',len(bad)); print('smallest interval miss:',miss)
