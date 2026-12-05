import random, itertools, sys
sys.path.insert(0,'.'); from single import cell_finals
from collections import Counter
rng=random.Random(int(sys.argv[1])); cnt=Counter(); bad=0
for trial in range(int(sys.argv[2])):
    nv=rng.choice([2,3,4]); m=rng.choice([2,3,4,5,6,7,8])
    cls=[[(v,rng.random()<.5) for v in rng.sample(range(nv),min(3,nv))] for _ in range(m)]
    sat=any(all(any(a[v]==s for v,s in c) for c in cls) for a in itertools.product([False,True],repeat=nv))
    # ports: u_v=3v, lT=3v+1, lF=3v+2, q_j=3nv+j
    fam=[]
    for v in range(nv): fam+= [frozenset({3*v,3*v+1}), frozenset({3*v,3*v+2})]
    for j,c in enumerate(cls): fam.append(frozenset({3*nv+j}|{3*v+(1 if s else 2) for v,s in c}))
    fam=list(dict.fromkeys(fam)); n=3*nv+m
    F=cell_finals(fam,n,1,1)
    P=frozenset(range(3*nv,n))
    rev=len({sum(f[p] for p in P)>=1 for f in F})>1
    cnt[('sat',sat,'probe reveals',rev)]+=1; bad+= (sat!=rev)
print(dict(cnt),'mismatches',bad)
