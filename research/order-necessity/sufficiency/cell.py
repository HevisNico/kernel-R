import itertools, sys
from collections import deque
def cell_explore(fam, n, t, C=None):
    """fam: list of frozensets of ports 0..n-1. sum>=t fires. Returns finals, reachable set."""
    if C is None: C = t
    start=(0,)*n; seen={start}; q=deque([start]); finals=set()
    while q:
        g=q.popleft(); fr=True
        for S in fam:
            if sum(g[p] for p in S) < t:
                h=list(g); w=False
                for p in S:
                    if h[p]<C: h[p]+=1; w=True
                if w:
                    fr=False; h=tuple(h)
                    if h not in seen: seen.add(h); q.append(h)
        if fr: finals.add(g)
    return finals, seen
def silent(g,S,t): return sum(g[p] for p in S)<t
def noncommuting(fam,n,t,seen):
    for g in seen:
        sil=[S for S in fam if silent(g,S,t)]
        for S,T in itertools.permutations(sil,2):
            h=list(g)
            for p in S: h[p]+=1
            if not silent(h,T,t): return (g,S,T)
    return None
