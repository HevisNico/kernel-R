import itertools, sys
from cell import *
from collections import Counter, defaultdict
from test3 import all_anchored, canon
def kills(fam,n,t,seen):
    ks=[]
    for g in seen:
        sil=[S for S in fam if silent(g,S,t)]
        for S,T in itertools.permutations(sil,2):
            if S&T and sum(g[p] for p in T)+len(S&T)>=t: ks.append((g,S,T))
    return ks
if __name__=="__main__":
    N=int(sys.argv[1]); TT=int(sys.argv[2])
    cnt=Counter(); seenc=set(); ex=defaultdict(list)
    for n in range(1,N+1):
        subs=[frozenset(c) for r in range(1,n+1) for c in itertools.combinations(range(n),r)]
        for m in range(1,len(subs)+1):
            for fam in itertools.combinations(subs,m):
                if set().union(*fam)!=set(range(n)): continue
                c=canon(fam,n)
                if c in seenc: continue
                seenc.add(c)
                for t in range(1,TT+1):
                    F,seen=cell_explore(fam,n,t); u=len(F)==1
                    ks=kills(fam,n,t,seen)
                    kf=not ks; xkf=not any(T-S for g,S,T in ks)
                    A=all_anchored(fam,n)
                    cnt[(u,A,kf,xkf)]+=1
                    if not u and xkf: ex['nonunique_but_no_exclusive_kill'].append((c,t))
                    if u and not (A or kf): ex['unique_unexplained'].append((c,t))
    print("(unique,anchored,killfree,excl-killfree)")
    for k,v in sorted(cnt.items()): print(k,v)
    for k,v in ex.items(): print(k,len(v),[(["".join(map(str,s)) for s in c],t) for c,t in v[:12]])
