import itertools, random, sys
from collections import deque, Counter
from closure import step
from net import make_net
from net2 import explore2, condC, condC2
def diamond(cells,lessons,C=4,limit=200000):
    n=sum(len(p) for p,_ in cells); st=(0,)*n; seen={st}; q=deque([st]); ok=True
    while q:
        g=q.popleft(); W=[]
        for L in lessons:
            h,w,_=step(cells,g,L,C)
            if w:
                W.append((L,h))
                if h not in seen: seen.add(h); q.append(h)
        for (L1,h1),(L2,h2) in itertools.combinations(W,2):
            a,w1,_=step(cells,h1,L2,C); b,w2,_=step(cells,h2,L1,C)
            if not (w1 and w2 and a==b): ok=False
    return ok
if __name__=="__main__":
    rng=random.Random(int(sys.argv[1])); N=int(sys.argv[2])
    cnt=Counter(); viol=0
    for _ in range(N):
        n_ext=rng.choice([2,3]); cells=make_net(rng,n_ext,rng.choice([1,2,3,4]))
        alls=[frozenset(s) for r in range(1,n_ext+1) for s in itertools.combinations(range(n_ext),r)]
        les=rng.sample(alls,rng.randint(2,len(alls)))
        r=explore2(cells,les)
        if r is None: continue
        F,P,W,Q=r; u=len(F)==1; cs=range(len(cells))
        comp=any(A&B for c in cs for A,B in itertools.combinations(P[c],2))
        if not comp: cnt['no competition',u]+=1; continue
        c2=all(condC2(W[c],Q[c]) for c in cs); d=diamond(cells,les)
        cnt[('competition', 'Cprime' if c2 else '-', 'diamond' if d else '-', 'unique' if u else 'multi')]+=1
        if (c2 or d) and not u: viol+=1
    for k,v in sorted(cnt.items(),key=str): print(k,v)
    print("violations",viol)
