import itertools, sys, pickle
from cell import *
from collections import defaultdict, Counter
from test3 import minimal, all_anchored, canon
def N1(fam,n):
    M=minimal(fam); return all(any(p in B for B in M) for p in range(n))
def N2(fam):
    M=minimal(fam)
    return all(frozenset().union(*[B for B in M if B<=S])==S for S in fam)
def N3(fam,t):
    M=minimal(fam)
    return all(t<=min(len(S),len(T)) for S,T in itertools.combinations(M,2) if S&T)
if __name__=="__main__":
    N=int(sys.argv[1]); T=int(sys.argv[2])
    cnt=Counter(); gray=defaultdict(list); seenc=set(); viol=[]
    for n in range(1,N+1):
        subs=[frozenset(c) for r in range(1,n+1) for c in itertools.combinations(range(n),r)]
        for m in range(1,len(subs)+1):
            for fam in itertools.combinations(subs,m):
                if set().union(*fam)!=set(range(n)): continue
                c=canon(fam,n)
                if c in seenc: continue
                seenc.add(c)
                for t in range(1,T+1):
                    F,seen=cell_explore(fam,n,t)
                    u=len(F)==1
                    nec=N1(fam,n) and N2(fam) and N3(fam,t)
                    A=all_anchored(fam,n)
                    cnt[(u,nec,A)]+=1
                    if u and not nec: viol.append((c,t))
                    if nec and not u and not A: gray[c].append((t,len(F)))
    print("classes",len(seenc)); 
    for k,v in sorted(cnt.items()): print("unique,necc,anchored",k,v)
    print("violations",viol[:20])
    print("gray zone (nec holds, not unique):",len(gray))
    for k,v in list(gray.items())[:40]: print(["".join(map(str,s)) for s in k],v)
