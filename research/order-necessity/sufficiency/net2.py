"""Refined network condition C': silent (writing) pulsed sets W_c anchored, each block saturated by a final pulsed set."""
import itertools, random, sys
from collections import deque, Counter
from closure import step
from net import offs_of, minimal, make_net
def explore2(cells,lessons,C=4,limit=200000):
    offs=offs_of(cells); n=sum(len(p) for p,_ in cells)
    st=(0,)*n; seen={st}; q=deque([st]); finals=set()
    P=[set() for _ in cells]; W=[set() for _ in cells]; Q=[set() for _ in cells]
    def pulses(g,L):
        fired=[]; out=[]
        for c,(ports,theta) in enumerate(cells):
            pul=frozenset(k for k,(tp,i) in enumerate(ports) if (tp=="x" and i in L) or (tp=="c" and fired[i]))
            s=sum(g[offs[c]+k] for k in pul); f=1 if (pul and s>=theta) else 0
            out.append((pul,f, pul and not f and any(g[offs[c]+k]<C for k in pul)))
            fired.append(f)
        return out
    while q:
        g=q.popleft(); fr=True
        for L in lessons:
            for c,(S,f,w) in enumerate(pulses(g,L)):
                if S: P[c].add(S)
                if w: W[c].add(S)
            h,wr,_=step(cells,g,L,C)
            if wr:
                fr=False
                if h not in seen:
                    seen.add(h); q.append(h)
                    if len(seen)>limit: return None
        if fr: finals.add(g)
    for f in finals:
        for L in lessons:
            for c,(S,_,_) in enumerate(pulses(f,L)):
                if S: Q[c].add(S)
    return finals,P,W,Q
def condC(Pc,Qc):
    M=minimal(Pc)
    if any(A&B for A,B in itertools.combinations(M,2)): return False
    if any(frozenset().union(*[B for B in M if B<=S])!=S for S in Pc): return False
    return all(B in Qc for B in M)
def condC2(Wc,Qc):
    if not Wc: return True
    M=minimal(Wc)
    if any(A&B for A,B in itertools.combinations(M,2)): return False
    if any(frozenset().union(*[B for B in M if B<=S])!=S for S in Wc): return False
    written=frozenset().union(*Wc)
    return all(any(B<=S and (S&written)==B for S in Qc) for B in M)
if __name__=="__main__":
    rng=random.Random(int(sys.argv[1])); N=int(sys.argv[2]); minles=int(sys.argv[3]) if len(sys.argv)>3 else 2
    cnt=Counter(); viol=[]
    for _ in range(N):
        n_ext=rng.choice([2,3]); cells=make_net(rng,n_ext,rng.choice([1,2,3,4]))
        alls=[frozenset(s) for r in range(1,n_ext+1) for s in itertools.combinations(range(n_ext),r)]
        les=rng.sample(alls,rng.randint(min(minles,len(alls)),len(alls)))
        r=explore2(cells,les)
        if r is None: continue
        F,P,W,Q=r; u=len(F)==1; cs=range(len(cells))
        comp=any(A&B for c in cs for A,B in itertools.combinations(P[c],2))
        c1=all(condC(P[c],Q[c]) for c in cs if P[c]); c2=all(condC2(W[c],Q[c]) for c in cs)
        cnt[(comp,c1,c2,u)]+=1
        if (c2 and not u) or (c1 and not c2): viol.append((cells,les))
    print("(competition, C, C', unique)")
    for k,v in sorted(cnt.items()): print(" ",k,v)
    print("violations:",len(viol)); print(viol[:3])
