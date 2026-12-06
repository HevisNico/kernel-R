"""Network check of the anchored-competition theorem. Model = closure.py (C=4)."""
import itertools, random, sys
from collections import deque, Counter
from closure import step

def offs_of(cells):
    o=[];i=0
    for p,_ in cells: o.append(i); i+=len(p)
    return o
def pulsed_sets(cells,g,L,offs):
    fired=[]; out=[]
    for c,(ports,theta) in enumerate(cells):
        pul=frozenset(k for k,(tp,i) in enumerate(ports) if (tp=="x" and i in L) or (tp=="c" and fired[i]))
        out.append(pul)
        s=sum(g[offs[c]+k] for k in pul)
        fired.append(1 if (pul and s>=theta) else 0)
    return out
def explore(cells,lessons,C=4,limit=200000):
    offs=offs_of(cells); n=sum(len(p) for p,_ in cells)
    st=(0,)*n; seen={st}; q=deque([st]); finals=set()
    P=[set() for _ in cells]; Q=[set() for _ in cells]
    while q:
        g=q.popleft(); fr=True
        for L in lessons:
            for c,S in enumerate(pulsed_sets(cells,g,L,offs)):
                if S: P[c].add(S)
            h,w,_=step(cells,g,L,C)
            if w:
                fr=False
                if h not in seen:
                    seen.add(h); q.append(h)
                    if len(seen)>limit: return None
        if fr:
            finals.add(g)
    for f in finals:
        for L in lessons:
            for c,S in enumerate(pulsed_sets(cells,f,L,offs)):
                if S: Q[c].add(S)
    return finals,P,Q
def minimal(fam): return [B for B in fam if not any(S<B for S in fam)]
def anchored_cell(Pc,Qc):
    M=minimal(Pc)
    if any(A&B for A,B in itertools.combinations(M,2)): return False
    if any(frozenset().union(*[B for B in M if B<=S])!=S for S in Pc): return False
    return all(B in Qc for B in M)
def structure(Pc):
    M=minimal(Pc)
    disj=not any(A&B for A,B in itertools.combinations(M,2))
    union=all(frozenset().union(*[B for B in M if B<=S])==S for S in Pc)
    comp=any(A&B for A,B in itertools.combinations(Pc,2))
    return disj,union,comp
def make_net(rng,n_ext,n_cells,max_in=3,thetas=(0.5,1.5,2.5)):
    cells=[]
    for c in range(n_cells):
        srcs=[("x",i) for i in range(n_ext)]+[("c",j) for j in range(c)]
        k=rng.randint(1,min(max_in,len(srcs)))
        cells.append((rng.sample(srcs,k),rng.choice(thetas)))
    return cells
if __name__=="__main__":
    rng=random.Random(int(sys.argv[1])); N=int(sys.argv[2])
    cnt=Counter(); viol=[]; disjcnt=Counter(); dex=[]
    for _ in range(N):
        n_ext=rng.choice([2,3]); cells=make_net(rng,n_ext,rng.choice([1,2,3,4]))
        alls=[frozenset(s) for r in range(1,n_ext+1) for s in itertools.combinations(range(n_ext),r)]
        les=rng.sample(alls,rng.randint(2,len(alls)))
        r=explore(cells,les)
        if r is None: continue
        F,P,Q=r; u=len(F)==1
        anc=all(anchored_cell(P[c],Q[c]) for c in range(len(cells)) if P[c])
        comp=any(structure(P[c])[2] for c in range(len(cells)) if P[c])
        cnt[(comp,anc,u)]+=1
        if anc and not u: viol.append((cells,les))
        # conjecture: all cells have disjoint minimal members => (unique iff anc)
        if all(structure(P[c])[0] for c in range(len(cells)) if P[c]):
            disjcnt[(anc,u)]+=1
            if u and not anc and len(dex)<5: dex.append((cells,[sorted(l) for l in les],[ (sorted(map(sorted,P[c])),sorted(map(sorted,Q[c]))) for c in range(len(cells))]))
    print("(competition, anchored-condition, unique):"); 
    for k,v in sorted(cnt.items()): print(" ",k,v)
    print("violations of theorem:",len(viol))
    print("cells all with disjoint minimal pulsed sets: (anchored, unique)",dict(disjcnt))
    for d in dex: print(d)
