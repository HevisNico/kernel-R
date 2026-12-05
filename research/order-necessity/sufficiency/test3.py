import itertools, sys
from cell import *
from collections import defaultdict, Counter
def minimal(fam): return [B for B in fam if not any(S<B for S in fam)]
def all_anchored(fam,n):
    for p in range(n):
        ok=False
        for B in minimal(fam):
            if p in B and all(B<=S for S in fam if S&B): ok=True
        if not ok: return False
    return True
def canon(fam,n):
    best=None
    for perm in itertools.permutations(range(n)):
        k=tuple(sorted(tuple(sorted(perm[p] for p in S)) for S in fam))
        if best is None or k<best: best=k
    return best
if __name__=="__main__":
    N=int(sys.argv[1]); T=int(sys.argv[2])
    cnt=Counter(); exc=defaultdict(list); seenc=set()
    for n in range(1,N+1):
        subs=[frozenset(c) for r in range(1,n+1) for c in itertools.combinations(range(n),r)]
        for m in range(1,len(subs)+1):
            for fam in itertools.combinations(subs,m):
                if set().union(*fam)!=set(range(n)): continue
                c=canon(fam,n)
                if c in seenc: continue
                seenc.add(c)
                A=all_anchored(fam,n)
                for t in range(1,T+1):
                    F,seen=cell_explore(fam,n,t)
                    u=len(F)==1
                    cnt[(A,u)]+=1
                    if u and not A: exc[c].append(t)
    print("classes",len(seenc),cnt)
    for k,v in exc.items(): print(["".join(map(str,s)) for s in k],v, "maxS",max(len(s) for s in k))
